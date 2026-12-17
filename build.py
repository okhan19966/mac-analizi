"""football-data.co.uk verisini indirir, index.html sitesini üretir.  Çalıştır: python build.py"""
import csv, io, json, datetime, urllib.request

LIGLER = {"T1":"Süper Lig","E0":"Premier League","SP1":"La Liga","I1":"Serie A","D1":"Bundesliga",
          "F1":"Ligue 1","N1":"Eredivisie","P1":"Portekiz","B1":"Belçika"}
SEZON_SAYISI = 3
ALANLAR = ["FTHG","FTAG","HTHG","HTAG","HST","AST","HC","AC","HY","AY"]

def indir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    ham = urllib.request.urlopen(req, timeout=30).read()
    return list(csv.DictReader(io.StringIO(ham.decode("utf-8-sig", errors="replace"))))

def tarih(s):
    g, a, y = s.split("/")
    return f"{'20' + y if len(y) == 2 else y}-{a}-{g}"

def sayi(s):
    try: return int(float(s))
    except (TypeError, ValueError): return None

def main():
    bugun = datetime.date.today()
    bas = bugun.year if bugun.month >= 7 else bugun.year - 1
    maclar = []
    for i in range(SEZON_SAYISI):
        y = bas - i
        for kod in LIGLER:
            try:
                satirlar = indir(f"https://www.football-data.co.uk/mmz4281/{y%100:02d}{(y+1)%100:02d}/{kod}.csv")
            except Exception as e:
                print("indirilemedi:", kod, y, e); continue
            for r in satirlar:
                if r.get("HomeTeam") and r.get("Date") and sayi(r.get("FTHG")) is not None:
                    maclar.append([kod, tarih(r["Date"]), r["HomeTeam"], r["AwayTeam"]] + [sayi(r.get(k)) for k in ALANLAR])
    if not maclar:
        raise SystemExit("Hiç veri indirilemedi, index.html değiştirilmedi.")
    maclar.sort(key=lambda m: m[1])
    veri = json.dumps({"lig": LIGLER, "m": maclar, "g": bugun.isoformat()}, ensure_ascii=False).replace("<", "\\u003c")
    open("index.html", "w", encoding="utf-8").write(SABLON.replace("__VERI__", veri))
    print(len(maclar), "maç yazıldı -> index.html")

SABLON = r"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Maç Analizi</title>
<style>
body{max-width:560px;margin:auto;padding:16px;background:#0f1720;color:#e8eef4;font:15px system-ui,sans-serif}
input,button{width:100%;box-sizing:border-box;padding:12px;margin-top:8px;border-radius:8px;border:1px solid #2c3d4f;background:#172331;color:inherit;font:inherit}
button{background:#19c6a0;color:#06231c;font-weight:700;border:0}
section{background:#172331;border-radius:10px;padding:12px;margin-top:12px}
h3{margin:0 0 8px;color:#19c6a0;font-size:16px}
table{width:100%;border-collapse:collapse}td{padding:5px 2px;border-top:1px solid #2c3d4f}td+td{text-align:right}
small{color:#8fa3b6}
</style></head><body>
<h2>Maç Analizi</h2><small id="g"></small>
<input id="ev" list="t" placeholder="Ev sahibi takım"><input id="dep" list="t" placeholder="Deplasman takımı"><datalist id="t"></datalist>
<button id="go">Analiz et</button><div id="out"></div>
<script>
const V=__VERI__;
const M=V.m.map(([div,date,h,a,hg,ag,ih,ia,hst,ast,hc,ac,hy,ay])=>({div,date,h,a,hg,ag,ih,ia,hst,ast,hc,ac,hy,ay}));
const $=id=>document.getElementById(id);
const team={};M.forEach(m=>{team[m.h]=m.div;team[m.a]=m.div});
$('t').innerHTML=Object.keys(team).sort().map(t=>`<option value="${t}">${V.lig[team[t]]}</option>`).join('');
$('g').textContent='Veri güncelleme: '+V.g+' • İstatistiktir, tavsiye değildir.';
const avg=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
const games=(l,t)=>l.filter(m=>m.h===t||m.a===t);
const pick=(m,t,h,a)=>m.h===t?m[h]:m[a];
const known=a=>a.filter(x=>x!==null);
const pois=(k,l)=>{let p=Math.exp(-l);for(let i=1;i<=k;i++)p*=l/i;return p};
const sec=(title,rows)=>`<section><h3>${title}</h3><table>${rows.map(r=>'<tr>'+r.map(c=>`<td>${c}</td>`).join('')+'</tr>').join('')}</table></section>`;
const find=s=>Object.keys(team).find(t=>t.toLocaleLowerCase('tr')===s.trim().toLocaleLowerCase('tr')||t.toLowerCase()===s.trim().toLowerCase());
function analyze(){
 const h=find($('ev').value),a=find($('dep').value);
 if(!h||!a||h===a){$('out').innerHTML=sec('Takım bulunamadı',[['Listeden iki farklı takım seç.']]);return}
 // lig ortalaması: ev sahibinin ligindeki son 380 maç
 const lg=M.filter(m=>m.div===team[h]).slice(-380),lh=avg(lg.map(m=>m.hg)),la=avg(lg.map(m=>m.ag)),g=(lh+la)/2;
 const sot=lg.filter(m=>m.hst!==null&&m.ast!==null),conv=sot.length?sot.reduce((s,m)=>s+m.hg+m.ag,0)/sot.reduce((s,m)=>s+m.hst+m.ast,0):null;
 const last=t=>games(M,t).slice(-20),H=last(h),A=last(a);
 const power=(l,t,att)=>{const v=l.map(m=>{const home=(m.h===t)===att,gl=home?m.hg:m.ag,s=home?m.hst:m.ast;return conv&&s!==null?(gl+s*conv)/2:gl});return (v.reduce((x,y)=>x+y,0)+5*g)/(v.length+5)/g};
 const xh=lh*power(H,h,true)*power(A,a,false),xa=la*power(A,a,true)*power(H,h,false);
 const P=[];let tot=0;for(let i=0;i<=10;i++)for(let j=0;j<=10;j++){const p=pois(i,xh)*pois(j,xa);P.push([i,j,p]);tot+=p}
 const pr=f=>'%'+Math.round(100*P.filter(x=>f(x[0],x[1])).reduce((s,x)=>s+x[2],0)/tot);
 let out='';
 if(team[h]!==team[a])out+=sec('Uyarı',[['Takımlar farklı liglerde, tahmin güvenilir değil.']]);
 if(H.length<6||A.length<6)out+=sec('Uyarı',[['Bu takımlardan birinin maç sayısı çok az.']]);
 out+=sec(h+' - '+a,[['Beklenen gol',xh.toFixed(2)+' – '+xa.toFixed(2)],['1 (ev kazanır)',pr((i,j)=>i>j)],['X (beraberlik)',pr((i,j)=>i===j)],['2 (deplasman)',pr((i,j)=>i<j)],
  ...[1.5,2.5,3.5].map(n=>[n+' Üst / Alt',pr((i,j)=>i+j>n)+' / '+pr((i,j)=>i+j<n)]),['KG Var / Yok',pr((i,j)=>i&&j)+' / '+pr((i,j)=>!i||!j)]]);
 out+=sec('En olası skorlar',[...P].sort((x,y)=>y[2]-x[2]).slice(0,5).map(([i,j,p])=>[i+' - '+j,'%'+(100*p/tot).toFixed(1)]));
 const stats=t=>{const l=games(M,t).slice(-10),n=l.length,say=f=>l.filter(f).length+'/'+n,ort=f=>{const v=avg(known(l.map(f)));return v===null?'-':v.toFixed(1)};
  const sum=(m,x,y)=>m[x]===null?null:m[x]+m[y];
  return [say(m=>pick(m,t,'hg','ag')>pick(m,t,'ag','hg')),say(m=>m.hg===m.ag),say(m=>pick(m,t,'hg','ag')<pick(m,t,'ag','hg')),ort(m=>pick(m,t,'hg','ag')),ort(m=>pick(m,t,'ag','hg')),
   say(m=>m.hg+m.ag>2),say(m=>m.hg&&m.ag),say(m=>m.ih!==null&&m.ih+m.ia>0),ort(m=>pick(m,t,'hc','ac')),ort(m=>sum(m,'hc','ac')),ort(m=>sum(m,'hy','ay'))]};
 const S=stats(h),T=stats(a);
 out+=sec('Son 10 maç',[['',h,a],...['Galibiyet','Beraberlik','Mağlubiyet','Attığı gol (ort.)','Yediği gol (ort.)','2.5 Üst','KG Var','İY 0.5 Üst','Kullandığı korner','Maç toplam korner','Maç toplam sarı kart'].map((k,i)=>[k,S[i],T[i]])]);
 const row=m=>[m.date.split('-').reverse().join('.'),m.h+' - '+m.a,m.hg+'-'+m.ag];
 for(const t of [h,a])out+=sec(t+': son 6 maç',games(M,t).slice(-6).reverse().map(row));
 const k=games(games(M,h),a).slice(-8).reverse();
 out+=sec('Aralarındaki maçlar',k.length?k.map(row):[['Son sezonlarda kayıt yok.']]);
 $('out').innerHTML=out}
$('go').onclick=analyze;
</script></body></html>
"""

if __name__ == "__main__":
    main()
