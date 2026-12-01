import csv,json
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score,precision_recall_fscore_support,confusion_matrix
ROOT=Path(__file__).resolve().parent

def load():
    with open(ROOT/'datos_sinteticos.csv',encoding='utf-8-sig') as f: return list(csv.DictReader(f))
def train():
    rows=load(); x=[r['contexto'] for r in rows]; y=[r['opcion_atencion_afin'] for r in rows]
    a,b,c,d=train_test_split(x,y,test_size=.25,random_state=42,stratify=y); result={}
    for name,est in [('regresion_logistica',LogisticRegression(max_iter=1000,random_state=42)),('random_forest',RandomForestClassifier(n_estimators=100,random_state=42)),('arbol_decision',DecisionTreeClassifier(random_state=42))]:
        model=Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2))),('classifier',est)]); model.fit(a,c); pred=model.predict(b); p,r,f,_=precision_recall_fscore_support(d,pred,average='macro',zero_division=0); result[name]={'accuracy':accuracy_score(d,pred),'precision_macro':p,'recall_macro':r,'f1_macro':f,'clases':sorted(set(y)),'matriz':confusion_matrix(d,pred,labels=sorted(set(y))).tolist()}
    return {'origen':'72 textos sintéticos aportados; nueva ejecución, no clínica','train':len(a),'test':len(b),'resultados':result}
def fit_model():
    rows=load(); model=Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2))),('classifier',LogisticRegression(max_iter=1000,random_state=42))]); model.fit([r['contexto'] for r in rows],[r['opcion_atencion_afin'] for r in rows]); return model
if __name__=='__main__':
    r=train(); (ROOT/'resultados.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)); print(json.dumps(r,ensure_ascii=False,indent=2))
