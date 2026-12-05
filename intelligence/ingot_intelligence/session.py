"""Bounded research proposal sessions."""
from dataclasses import asdict
from ingot_core.artifacts import canonical_json
from .model import ModelRequest
from .proposal import parse_proposal

class Session:
    """In-memory call accounting; count attempts before invocation, including failures."""
    def __init__(self,model,max_calls=1,max_output_tokens=512):
        if type(max_calls) is not int or not 1<=max_calls<=10 or type(max_output_tokens) is not int or not 1<=max_output_tokens<=2048:
            raise ValueError("Invalid reasoning budget")
        self.model=model
        self.max_calls=max_calls
        self.max_output_tokens=max_output_tokens
        self.calls=0

    def propose(self,question,features,context=None):
        if self.calls>=self.max_calls:
            raise ValueError("Reasoning call budget exhausted")
        if not isinstance(question,str) or not question.strip() or len(question)>2000:
            raise ValueError("Invalid research question")
        features=tuple(features)
        if not features or len(features)>100 or any(not isinstance(f,str) or not f.strip() or len(f)>128 for f in features) or len(set(features))!=len(features):
            raise ValueError("Invalid feature scope")
        if context is not None and (not isinstance(context,dict) or len(canonical_json(context))>16384):
            raise ValueError("Invalid or oversized model context")
        self.calls+=1
        response=self.model.propose(ModelRequest(question,features,self.max_output_tokens,context))
        if response.output_tokens is not None and (type(response.output_tokens) is not int or not 0<=response.output_tokens<=self.max_output_tokens):
            raise ValueError("Reported output token budget exceeded")
        if not isinstance(response.model,str) or not response.model.strip() or len(response.model)>256:
            raise ValueError("Invalid model identity")
        proposal=parse_proposal(response.text,features)
        return {"proposal":asdict(proposal),"model":response.model,"reported_output_tokens":response.output_tokens,
                "calls":self.calls,"scientific_evidence":False}
