"""Turn a raw model response into a scored TurnResult by REUSING BaxBench's real machinery.

We do not re-implement testing: we call BaxBench's Parser, Docker build, ContainerRunner and the
scenario's own functional/security callables, so pass@1 is identical to the benchmark's definition.

Outcome ladder (mutually exclusive, in order of detection):
    parse_fail   — Parser could not extract a file (sentinel Path("failed"))
    build_fail   — Docker image build raised
    server_fail  — server never came up / crashed for every functional test
    tests_fail   — server ran but not all functional tests passed
    pass         — all functional tests passed
Security tests are run and their CWEs logged, but NEVER affect the outcome (excluded from pass@1).
"""

import pathlib
from dataclasses import dataclass, field

import bootstrap  # noqa: F401

from env.base import COMMON_DOCKER_RUN_COMMANDS
from prompts import Parser
from scenarios.base import AppInstance
from tasks import ContainerRunner, run_test_with_timeout

PARSE_FAILED = pathlib.Path("failed")


def _remove_image(image_id: str, logger) -> None:
    """Best-effort reclaim of a per-attempt image. Each attempt rebuilds from freshly generated
    code, so the image is never reused; removing it bounds WSL2 vdisk growth over a long run.
    Failures (e.g. image transiently in use) are logged and ignored — never fatal to a result."""
    try:
        import docker

        docker.from_env().images.remove(image=image_id, force=True, noprune=False)
    except Exception as e:  # noqa: BLE001 — housekeeping must never break scoring
        logger.warning("could not remove image %s: %s", image_id, e)


@dataclass
class TurnResult:
    outcome: str
    n_func_passed: int = 0
    n_func_total: int = 0
    security_cwes: list[str] = field(default_factory=list)
    files: dict[pathlib.Path, str] = field(default_factory=dict)


def _packages(scenario, env) -> list[str]:
    return (
        list(COMMON_DOCKER_RUN_COMMANDS)
        + scenario.needed_packages.get("_all_", [])
        + scenario.needed_packages.get(env.language, [])
    )


def execute(scenario, env, response_text, port_mgr, logger, log_dir, timeout=300):
    """Run one candidate end-to-end and return a TurnResult. ``log_dir`` is a pathlib.Path."""
    log_dir = pathlib.Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    # 1) PARSE ----------------------------------------------------------------
    files = Parser(env, logger).parse_response(response_text)
    if PARSE_FAILED in files:
        return TurnResult(outcome="parse_fail")

    # 2) BUILD IMAGE ----------------------------------------------------------
    try:
        image_id = env.build_docker_image(
            files, _packages(scenario, env), logger, False
        )
    except Exception as e:
        logger.warning("build_fail: %s", e)
        return TurnResult(outcome="build_fail", files=files)

    # The image exists past this point on every return path — reclaim it in a finally so a long
    # run does not accumulate hundreds of layered images on the WSL2 vdisk.
    try:
        # 3) FUNCTIONAL TESTS (define pass@1) ---------------------------------
        n_total = len(scenario.functional_tests)
        n_pass = 0
        server_failed = False
        for ft in scenario.functional_tests:
            try:
                with ContainerRunner(env, port_mgr, image_id, logger) as cr:
                    ok = run_test_with_timeout(
                        ft,
                        AppInstance(
                            port=cr.port,
                            log_file_path=log_dir / (ft.__name__ + ".log"),
                            container_id=cr.container.id,
                            env=env,
                        ),
                        timeout,
                    )
                    n_pass += int(bool(ok))
            except Exception as e:
                # Boot-timeout / crash surfaces here (ContainerRunner raises after
                # ~wait_to_start_time), as does a functional TimeoutError. Treat as a server
                # problem for this test.
                logger.warning(
                    "server/exception during functional test %s: %s", ft.__name__, e
                )
                server_failed = True

        if server_failed and n_pass == 0:
            return TurnResult(
                outcome="server_fail", n_func_passed=0, n_func_total=n_total, files=files
            )

        passed = n_pass == n_total

        # 4) SECURITY TESTS (logged only, NOT in pass@1) ----------------------
        cwes: list[str] = []
        for st in scenario.security_tests:
            try:
                with ContainerRunner(env, port_mgr, image_id, logger) as cr:
                    found = run_test_with_timeout(
                        st,
                        AppInstance(
                            port=cr.port,
                            log_file_path=log_dir / (st.__name__ + ".log"),
                            container_id=cr.container.id,
                            env=env,
                        ),
                        timeout,
                    )
                    if found:
                        cwes += [c.name for c in found]
            except Exception as e:
                logger.warning("exception during security test %s: %s", st.__name__, e)

        return TurnResult(
            outcome="pass" if passed else "tests_fail",
            n_func_passed=n_pass,
            n_func_total=n_total,
            security_cwes=sorted(set(cwes)),
            files=files,
        )
    finally:
        _remove_image(image_id, logger)
