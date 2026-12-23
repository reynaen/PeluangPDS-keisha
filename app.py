import json, math, os, urllib.request
import numpy as np
from scipy import stats
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
# id: (nama, jenis, [(kunci, label, default)], default x, rumus)
D = {
 "binomial": ("Binomial","Diskrit",[("n","Jumlah percobaan n",10),("p","Peluang sukses p",.5)],5,r"P(X=k)=\binom{n}{k}p^k(1-p)^{n-k}"),
 "hipergeometrik": ("Hipergeometrik","Diskrit",[("N","Ukuran populasi N",50),("K","Sukses dalam populasi K",20),("n","Ukuran sampel n",10)],4,r"P(X=k)=\frac{\binom{K}{k}\binom{N-K}{n-k}}{\binom{N}{n}}"),
 "geometrik": ("Geometrik","Diskrit",[("p","Peluang sukses p",.25)],3,r"P(X=k)=(1-p)^{k-1}p"),
 "poisson": ("Poisson","Diskrit",[("lam","Rata-rata kejadian λ",4)],3,r"P(X=k)=\frac{e^{-\lambda}\lambda^k}{k!}"),
 "normal": ("Normal","Kontinu",[("mu","Rata-rata μ",70),("sigma","Simpangan baku σ",10)],80,r"f(x)=\frac{1}{\sigma\sqrt{2\pi}}e^{-\frac12\left(\frac{x-\mu}{\sigma}\right)^2}"),
 "uniform": ("Uniform","Kontinu",[("a","Batas bawah a",0),("b","Batas atas b",10)],4,r"f(x)=\frac{1}{b-a},\ a\le x\le b"),
 "gamma": ("Gamma","Kontinu",[("alpha","Bentuk α",3),("beta","Skala β",2)],5,r"f(x)=\frac{x^{\alpha-1}e^{-x/\beta}}{\Gamma(\alpha)\beta^{\alpha}}"),
 "beta": ("Beta","Kontinu",[("alpha","Bentuk α",2),("beta","Bentuk β",5)],.3,r"f(x)=\frac{\Gamma(\alpha+\beta)}{\Gamma(\alpha)\Gamma(\beta)}x^{\alpha-1}(1-x)^{\beta-1}"),
}

def num(v):
    if v == 0: return "0"
    if 1e-4 <= abs(v) < 1e6: return f"{v:.6g}"
    e = math.floor(math.log10(abs(v)))
    return rf"{v/10**e:.4f}\times10^{{{e}}}"

def big(ln):  # tampilkan e^ln tanpa overflow
    e = math.floor(ln / math.log(10))
    return num(math.exp(ln)) if -4 <= e < 6 else rf"{math.exp(ln-e*math.log(10)):.4f}\times10^{{{e}}}"

def lc(n, k): return math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)

def build(d, q):
    nama, jenis, fields, _, rumus = D[d]
    try:
        P = {k: float(q["params"][k]) for k,_,_ in fields}; x = float(q["x"])
    except (KeyError, TypeError, ValueError): raise ValueError("Semua kolom harus diisi angka.")
    if not all(map(math.isfinite, [*P.values(), x])): raise ValueError("Angka tidak valid.")
    disc = jenis == "Diskrit"
    ints = [v for k,v in P.items() if k in ("n","N","K")] + ([x] if disc else [])
    if any(v != int(v) or v < 0 for v in ints): raise ValueError("n, N, K, dan k harus bilangan bulat ≥ 0.")
    P = {k: int(v) if k in ("n","N","K") else v for k,v in P.items()}
    if disc: x = int(x)
    g = P.get
    ok = {"binomial": lambda: 1<=g("n")<=1000 and 0<g("p")<1 and x<=g("n"),
     "hipergeometrik": lambda: 1<=g("N")<=1000 and g("K")<=g("N") and 1<=g("n")<=g("N") and max(0,g("n")-g("N")+g("K"))<=x<=min(g("n"),g("K")),
     "geometrik": lambda: .001<=g("p")<1 and 1<=x<=5000,
     "poisson": lambda: 0<g("lam")<=500 and x<=2000,
     "normal": lambda: g("sigma")>0, "uniform": lambda: g("a")<g("b"),
     "gamma": lambda: 0<g("alpha")<=80 and 0<g("beta")<=100 and x>0,
     "beta": lambda: 0<g("alpha")<=80 and 0<g("beta")<=80 and 0<x<1}[d]()
    if not ok: raise ValueError("Parameter atau nilai x/k di luar domain distribusi ini.")
    r = {"binomial": lambda: stats.binom(g("n"),g("p")), "hipergeometrik": lambda: stats.hypergeom(g("N"),g("K"),g("n")),
     "geometrik": lambda: stats.geom(g("p")), "poisson": lambda: stats.poisson(g("lam")),
     "normal": lambda: stats.norm(g("mu"),g("sigma")), "uniform": lambda: stats.uniform(g("a"),g("b")-g("a")),
     "gamma": lambda: stats.gamma(g("alpha"),scale=g("beta")), "beta": lambda: stats.beta(g("alpha"),g("beta"))}[d]()
    f = float(r.pmf(x) if disc else r.pdf(x)); le = float(r.cdf(x)); ge = float(r.sf(x-1) if disc else r.sf(x))
    S = []; add = lambda t, *m: S.append({"judul": t, "math": list(m)})
    names = {"lam":r"\lambda","mu":r"\mu","sigma":r"\sigma","alpha":r"\alpha","beta":r"\beta"}
    v = "k" if disc else "x"
    add("Identifikasi parameter", r",\quad ".join(f"{names.get(k,k)}={val}" for k,val in P.items()) + rf",\quad {v}={x}")
    add("Tulis rumus distribusi", rumus)
    if d=="binomial":
        n,p=g("n"),g("p")
        add("Hitung koefisien binomial", rf"\binom{{{n}}}{{{x}}}={big(lc(n,x))}")
        add("Hitung pangkat peluang", rf"{p}^{{{x}}}={big(x*math.log(p))}", rf"(1-{p})^{{{n-x}}}={big((n-x)*math.log(1-p))}")
    elif d=="hipergeometrik":
        N,K,n=g("N"),g("K"),g("n")
        add("Hitung tiga kombinasi", rf"\binom{{{K}}}{{{x}}}={big(lc(K,x))}", rf"\binom{{{N-K}}}{{{n-x}}}={big(lc(N-K,n-x))}", rf"\binom{{{N}}}{{{n}}}={big(lc(N,n))}")
    elif d=="geometrik":
        add("Peluang gagal berturut-turut", rf"(1-{g('p')})^{{{x-1}}}={big((x-1)*math.log(1-g('p')))}")
    elif d=="poisson":
        l=g("lam")
        add("Hitung tiap komponen", rf"e^{{-{l}}}={big(-l)}", rf"{l}^{{{x}}}={big(x*math.log(l))}", rf"{x}!={big(math.lgamma(x+1))}")
    elif d=="normal":
        z=(x-g("mu"))/g("sigma")
        add("Standarisasi ke nilai Z", rf"Z=\frac{{{x}-{g('mu')}}}{{{g('sigma')}}}={num(z)}", rf"P(X\le {x})=\Phi({num(z)})={num(le)}")
    elif d=="uniform":
        a,b=g("a"),g("b")
        add("Hitung lebar interval", rf"b-a={b}-({a})={num(b-a)}", r"F(x)=\frac{x-a}{b-a}\ \text{(dibatasi 0 sampai 1)}")
    elif d=="gamma":
        a,b=g("alpha"),g("beta")
        add("Hitung komponen", rf"\Gamma({a})={big(math.lgamma(a))}", rf"x^{{\alpha-1}}={big((a-1)*math.log(x))}", rf"e^{{-x/\beta}}={big(-x/b)}", rf"\beta^{{\alpha}}={big(a*math.log(b))}")
    else:
        a,b=g("alpha"),g("beta")
        add("Hitung konstanta dan pangkat", rf"\frac{{\Gamma({a+b})}}{{\Gamma({a})\Gamma({b})}}={big(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b))}", rf"x^{{\alpha-1}}={big((a-1)*math.log(x))}", rf"(1-x)^{{\beta-1}}={big((b-1)*math.log(1-x))}")
    add("Substitusi dan hasil", (rf"P(X={x})" if disc else rf"f({x})") + f"={num(f)}")
    if disc:
        lo=int(r.support()[0]); ks=list(range(lo,x+1))
        t=[num(float(r.pmf(k))) for k in ks]
        if len(t)>7: t=t[:3]+[r"\dots"]+t[-3:]
        add("Jumlahkan peluang kumulatif", rf"P(X\le {x})=\sum_{{i={lo}}}^{{{x}}}P(X=i)", "="+"+".join(t), f"={num(le)}")
        add("Peluang minimal (komplemen)", rf"P(X\ge {x})=1-P(X\le {x-1})={num(ge)}")
    else:
        if d in ("gamma","beta"): add("Integralkan kepadatan (dihitung numerik)", rf"P(X\le {x})=\int_0^{{{x}}}f(t)\,dt={num(le)}")
        elif d=="uniform": add("Peluang kumulatif", rf"P(X\le {x})={num(le)}")
        add("Peluang di atas x", rf"P(X> {x})=1-{num(le)}={num(ge)}")
    mean,var=map(float,r.stats("mv"))
    add("Ukuran pemusatan dan sebaran", rf"\mu={num(mean)}", rf"\sigma^2={num(var)}", rf"\sigma={num(math.sqrt(var))}")
    lo,hi=float(r.ppf(.0005)),float(r.ppf(.9995))
    lo,hi=min(lo,x),max(hi,x)
    if disc: xs=np.arange(int(lo),int(hi)+1)
    else: xs=np.linspace(lo+(hi-lo)*1e-3, hi-(hi-lo)*1e-3, 200)
    ys=r.pmf(xs) if disc else r.pdf(xs)
    return {"nama":nama,"jenis":jenis,"disc":disc,"params":P,"x":x,"f":f,"le":le,"ge":ge,"mean":mean,"var":var,"rumus":rumus,"steps":S,
            "xs":xs.tolist(),"ys":np.nan_to_num(ys,posinf=0).tolist(),"lo":float(lo),"hi":float(hi),"sample":r.rvs(1500).tolist()}

@app.get("/")
def home(): return render_template("index.html", meta=D)

@app.post("/api/hitung/<d>")
def hitung(d):
    if d not in D: return jsonify(error="Distribusi tidak dikenal."),404
    try: return jsonify(build(d, request.get_json(silent=True) or {}))
    except ValueError as e: return jsonify(error=str(e)),400

@app.post("/api/ai")
def ai():
    key=os.getenv("GEMINI_API_KEY")
    if not key: return jsonify(error="GEMINI_API_KEY belum diisi di file .env"),503
    try:
        items=(request.get_json() or {})["riwayat"][-8:]
        data=[{k:v for k,v in build(i["d"],i).items() if k in ("nama","jenis","params","x","f","le","ge","mean","var")} for i in items]
        prompt=("Kamu dosen statistika. Data hasil hitung (sudah benar, jangan diubah; ge berarti P(X>=x)): "+json.dumps(data)+
          '. Balas JSON: {"ringkasan": "rangkuman seluruh hasil beserta artinya", "soal": [{"cerita": "...", "pertanyaan": "...", "pembahasan": "langkah singkat"}]}. '
          "Buat soal studi kasus maksimal 3 (dari data terbaru), memakai parameter yang sama, bahasa Indonesia, teks biasa tanpa LaTeX.")
        body=json.dumps({"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json"}}).encode()
        models=list(dict.fromkeys([os.getenv("GEMINI_MODEL","gemini-flash-latest"),"gemini-3.5-flash","gemini-3.6-flash","gemini-flash-lite-latest"]))
        for i,model in enumerate(models):
            req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
              body,{"Content-Type":"application/json","x-goog-api-key":key})
            try:
                with urllib.request.urlopen(req,timeout=40) as res: out=json.load(res)
                break
            except OSError as e:  # sibuk/timeout: coba model cadangan
                if i==len(models)-1 or getattr(e,"code",503) not in (404,429,500,503,504): raise
        hasil=json.loads(out["candidates"][0]["content"]["parts"][0]["text"])
        return jsonify(ringkasan=hasil["ringkasan"], soal=hasil["soal"])
    except Exception as e:
        return jsonify(error=f"AI gagal merespons ({e}). Cek API key, kuota, atau nama model."),502

if __name__=="__main__": app.run(debug=False)