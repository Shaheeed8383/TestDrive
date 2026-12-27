"""Build read-only lookup plans. Expected answers never enter the model."""
import json,sys

def plan(notes,goals,model):
    import numpy as np
    keys=sorted(notes)
    docs=[key+' '+notes[key][:3500] for key in keys]
    vectors=model.encode(docs+goals)
    vectors=vectors/np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-8)
    scores=vectors[len(keys):] @ vectors[:len(keys)].T
    plans=[]
    for goal,row in zip(goals,scores):
        candidates=sorted(range(len(keys)),key=lambda i:-float(row[i]))[:3]
        plans.append(dict(rank=candidates))
    return plans

if __name__=='__main__':
    from model2vec import StaticModel
    spec=json.load(sys.stdin)
    model=StaticModel.from_pretrained('embed')
    print(json.dumps(plan(spec['notes'],spec['goals'],model)))
