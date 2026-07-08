import os
from openai import OpenAI

def ok(name, **kw):

    try:
        OpenAI(**kw).chat.completions.create(
            model=name, messages=[{'role':'user','content':'ping'}], max_tokens=1)
        print('OK  ', name)
        
    except Exception as e:
        print('FAIL', name, '->', type(e).__name__)

assert os.environ.get('OPENAI_API_KEY'),   'OPENAI_API_KEY not exported'
assert os.environ.get('TOGETHER_API_KEY'), 'TOGETHER_API_KEY not exported'

ok('gpt-4o-mini', api_key=os.environ['OPENAI_API_KEY'])
ok('Qwen/Qwen3-235B-A22B-Instruct-2507-FP8', api_key=os.environ['TOGETHER_API_KEY'], base_url='https://api.together.ai/v1')