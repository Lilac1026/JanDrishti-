import base64,requests
from ..config import settings
LANGS={"en":"English","hi":"Hindi","bn":"Bengali","gu":"Gujarati","kn":"Kannada","ml":"Malayalam","mr":"Marathi","or":"Odia","pa":"Punjabi","ta":"Tamil","te":"Telugu","as":"Assamese"}
class Bhashini:
 def __init__(self): self.cache={}
 def enabled(self): return bool(settings.BHASHINI_USER_ID and settings.BHASHINI_API_KEY)
 def config(self,source,target=None,tasks=("translation",)):
  key=(source,target,tasks)
  if key in self.cache:return self.cache[key]
  if not self.enabled():return None
  req={"pipelineTasks":[{"taskType":t,"config":{"language":{"sourceLanguage":source,**({"targetLanguage":target} if target and t=="translation" else {})}}} for t in tasks],
       "pipelineRequestConfig":{"pipelineId":settings.BHASHINI_PIPELINE_ID}}
  r=requests.post(settings.BHASHINI_CONFIG_URL,json=req,headers={"userID":settings.BHASHINI_USER_ID,"ulcaApiKey":settings.BHASHINI_API_KEY},timeout=30)
  r.raise_for_status();d=r.json();self.cache[key]=d;return d
 def translate(self,text,source,target="en"):
  if source==target:return text
  if not self.enabled():return text
  d=self.config(source,target,("translation",))
  cfg=next(x for x in d["pipelineResponseConfig"] if x["taskType"]=="translation")["config"][0]
  body={"pipelineTasks":[{"taskType":"translation","config":{"language":{"sourceLanguage":source,"targetLanguage":target},"serviceId":cfg["serviceId"]}}],
        "inputData":{"input":[{"source":text}]}}
  r=requests.post(settings.BHASHINI_INFERENCE_URL,headers={"Authorization":d["pipelineInferenceAPIEndPoint"]["inferenceApiKey"]["value"]},json=body,timeout=60)
  r.raise_for_status();return r.json()["pipelineResponse"][0]["output"][0]["target"]
 def asr(self,audio_bytes,source,fmt="flac",rate=16000):
  if not self.enabled():return None
  d=self.config(source,None,("asr",))
  cfg=next(x for x in d["pipelineResponseConfig"] if x["taskType"]=="asr")["config"][0]
  body={"pipelineTasks":[{"taskType":"asr","config":{"language":{"sourceLanguage":source},"serviceId":cfg["serviceId"],"audioFormat":fmt,"samplingRate":rate}}],
        "inputData":{"audio":[{"audioContent":base64.b64encode(audio_bytes).decode()}]}}
  r=requests.post(settings.BHASHINI_INFERENCE_URL,headers={"Authorization":d["pipelineInferenceAPIEndPoint"]["inferenceApiKey"]["value"]},json=body,timeout=120)
  r.raise_for_status();return r.json()["pipelineResponse"][0]["output"][0]["source"]
bhashini=Bhashini()
