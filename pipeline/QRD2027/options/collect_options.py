"""NSE NIFTY daily options-volume audit. Run with Python 3 and pandas.
No target/return outcomes are used in the options feature construction.
Example: python collect_options.py --master master_dataset.csv --output options_out --mode full
"""
import argparse, concurrent.futures, csv, datetime as dt, hashlib, io, json, math, pathlib, time, urllib.request, zipfile
import pandas as pd
import threading, urllib.error
blocked=threading.Event()

BASE = "https://nsearchives.nseindia.com/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36"

def url_for(d, modern=None):
    x = dt.date.fromisoformat(d)
    modern = d >= "2024-07-08" if modern is None else modern
    if modern:
        return BASE + f"content/fo/BhavCopy_NSE_FO_0_0_0_{x:%Y%m%d}_F_0000.csv.zip"
    return BASE + f"content/historical/DERIVATIVES/{x:%Y}/{x:%b}".replace(x.strftime("%b"),x.strftime("%b").upper()) + f"/fo{x:%d}{x:%b}".replace(x.strftime("%b"),x.strftime("%b").upper()) + f"{x:%Y}bhav.csv.zip"

def legacy_stamp(t):
    pattern = '%d-%b-%y' if len(t.rsplit('-',1)[-1])==2 else '%d-%b-%Y'
    return dt.datetime.strptime(t,pattern).date().isoformat()

def parse(d, data, spot):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None: raise ValueError("ZIP CRC failure")
        members = [n for n in z.namelist() if n.lower().endswith(".csv") and not n.endswith("/")]
        if len(members) != 1: raise ValueError("unexpected CSV member count")
        with z.open(members[0]) as member:
            rd = csv.DictReader(io.TextIOWrapper(member, encoding="utf-8-sig"))
            legacy = "INSTRUMENT" in rd.fieldnames
            all_rows = [r for r in rd if r.get("SYMBOL",r.get("TckrSymb")) == "NIFTY"]
    fut, opts, underlying = {}, {}, []
    for r in all_rows:
        kind = r["INSTRUMENT" if legacy else "FinInstrmTp"]
        if kind not in ("OPTIDX","FUTIDX","IDO","IDF"): continue
        date = legacy_stamp(r["TIMESTAMP"]) if legacy else r["TradDt"]
        if date != d: raise ValueError("trade date mismatch")
        exp = legacy_stamp(r["EXPIRY_DT"]) if legacy else r["XpryDt"]
        if not legacy and r["FininstrmActlXpryDt"] and r["FininstrmActlXpryDt"] != exp: raise ValueError("actual expiry mismatch")
        volume = float(r["CONTRACTS" if legacy else "TtlTradgVol"])
        if not math.isfinite(volume) or volume < 0 or volume != int(volume): raise ValueError("invalid volume")
        close = float(r["CLOSE" if legacy else "ClsPric"] or 'nan')
        if not legacy:
            u = float(r["UndrlygPric"] or 'nan')
            if math.isfinite(u) and u>0: underlying.append(u)
        if kind in ("FUTIDX","IDF"):
            if exp in fut: raise ValueError("duplicate future")
            fut[exp] = (close,int(volume))
        else:
            side = r["OPTION_TYP" if legacy else "OptnTp"]
            strike = float(r["STRIKE_PR" if legacy else "StrkPric"])
            if side not in ("PE","CE") or not math.isfinite(strike) or strike<=0: raise ValueError("invalid option")
            key=(exp,strike,side)
            if key in opts: raise ValueError("duplicate option")
            opts[key]=int(volume)
    if not opts or not fut: raise ValueError("missing NIFTY options or futures")
    origin = dt.date.fromisoformat(d)
    eligible = sorted((abs((dt.date.fromisoformat(e)-origin).days-30),e,p,v)
                      for e,(p,v) in fut.items() if 10 <= (dt.date.fromisoformat(e)-origin).days <= 50 and p>0 and math.isfinite(p) and v>0)
    if not eligible: raise ValueError("no eligible actively traded futures expiry")
    _, expiry, F, fvol = eligible[0]
    # Compare equally wide OTM log-moneyness wings at one common monthly future expiry.
    totals = dict(PE=0,CE=0); listed=dict(PE=0,CE=0); active=dict(PE=0,CE=0)
    for (e,k,side),v in opts.items():
        if e != expiry: continue
        m=math.log(k/F)
        if (side=="PE" and -.05<=m<=-.01) or (side=="CE" and .01<=m<=.05):
            totals[side]+=v; listed[side]+=1; active[side]+=int(v>0)
    if not totals["PE"] or not totals["CE"]: raise ValueError("zero/missing wing volume, do not impute")
    return dict(date=d,format="legacy" if legacy else "UDiFF",expiry=expiry,dte=(dt.date.fromisoformat(expiry)-origin).days,
        futures_close=F,futures_volume=fvol,nifty_option_rows=len(opts),put_volume=totals["PE"],call_volume=totals["CE"],
        put_listed=listed["PE"],call_listed=listed["CE"],put_active=active["PE"],call_active=active["CE"],
        ovi=math.log(totals["PE"]/totals["CE"]),pcr=totals["PE"]/totals["CE"],
        nifty_close=spot,underlying_max_abs_diff=max((abs(u-spot) for u in underlying), default=None))

def fetch_one(args):
    d,spot,outdir=args; path=outdir/"raw"/(d+".zip"); url=url_for(d)
    meta={}
    try:
        if path.exists():
            b=path.read_bytes()
        else:
            # Official NSE only. No retries on access denial or rate-limit; record a gap.
            if blocked.is_set(): return dict(date=d,source_url=url,status="not_attempted",error="collection stopped")
            req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"*/*"})
            with urllib.request.urlopen(req,timeout=25) as resp:
                b=resp.read()
            # Preserve downloaded raw even if the selected expiry/wing is unavailable.
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                if z.testzip() is not None: raise ValueError("ZIP CRC failure")
            path.write_bytes(b)
        meta={"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)}
        f=parse(d,b,spot)
        return {**f,"source_url":url,**meta,"status":"ok","error":""}
    except Exception as e:
        if isinstance(e,urllib.error.HTTPError) and e.code in (403,429): blocked.set()
        return dict(date=d,source_url=url,**meta,status="failed",error=repr(e))

def main():
    p=argparse.ArgumentParser();p.add_argument("--master",required=True);p.add_argument("--output",required=True)
    p.add_argument("--mode",choices=["pilot","full"],default="pilot");p.add_argument("--workers",type=int,default=3)
    args=p.parse_args()
    if not 1<=args.workers<=4: p.error("use at most four workers")
    master=pd.read_csv(args.master,usecols=["date","nifty"]); master=master[master.date.between("2011-01-01","2026-12-29")].sort_values("date")
    if master.date.duplicated().any() or master.nifty.isna().any(): raise ValueError("invalid master calendar")
    output=pathlib.Path(args.output);(output/"raw").mkdir(parents=True,exist_ok=True)
    if args.mode=="pilot":
        quarters=pd.to_datetime(master.date).dt.to_period("Q")
        inds=[]
        for q,g in master.groupby(quarters):
            mid=dt.date(q.year,(q.quarter-1)*3+2,15)
            inds.append(min(g.index,key=lambda i:abs((dt.date.fromisoformat(master.loc[i,"date"])-mid).days)))
        # Add official format probes and last known session.
        extra=["2011-01-03","2013-06-03","2015-01-05","2017-06-01","2019-12-02","2020-01-01","2022-06-01","2024-07-05","2024-07-08","2024-12-30","2026-12-29"]
        master=master.loc[master.index.isin(inds)|master.date.isin(extra)]
    tasks=[(r.date,r.nifty,output) for r in master.itertuples(index=False)]
    # Small fixed chunks enable resume and stop if rate limiting appears.
    rows=[]
    for lo in range(0,len(tasks),20):
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            rows.extend(ex.map(fetch_one,tasks[lo:lo+20]))
        frame=pd.DataFrame(rows)
        frame.to_csv(output/(args.mode+"_audit.csv"),index=False)
        print(f"{len(rows)}/{len(tasks)}: {sum(r['status']=='ok' for r in rows)} valid",flush=True)
        if any("HTTP Error 429" in r.get("error","") or "HTTP Error 403" in r.get("error","") for r in rows[-20:]):
            print("Access denial/rate limit encountered; stopping collection.",flush=True);break
        time.sleep(1)
    if len(rows)<len(tasks):
        rows.extend(dict(date=d,source_url=url_for(d),status="not_attempted",error="collection stopped") for d,_,_ in tasks[len(rows):])
    frame=pd.DataFrame(rows)
    frame.to_csv(output/(args.mode+"_audit.csv"),index=False)
    frame[frame.status=="ok"].to_csv(output/(args.mode+"_features.csv"),index=False)

if __name__=="__main__":main()
