import sqlite3,sys,json,gzip,base64,io
sys.stdout.reconfigure(encoding='utf-8')
con=sqlite3.connect('file:E:/LCEDA-Pro/projects/MQY_test.eprj2?mode=ro',uri=True)
cur=con.cursor()
cur.execute("SELECT uuid,title,docType,dataStr FROM documents")
out={}
for u,t,dt,ds in cur.fetchall():
    s=ds
    if s.startswith('base64'): s=s[6:]
    s=s.strip()
    s=s+'='*((4-len(s)%4)%4)
    raw=base64.b64decode(s)
    # 可能是 'base64'+gzip；尝试多种
    data=None
    for attempt in [lambda r: gzip.decompress(r),
                    lambda r: gzip.decompress(r[6:]),
                    lambda r: gzip.decompress(base64.b64decode(r)),
                    lambda r: r]:
        try:
            data=attempt(raw); break
        except Exception: pass
    if data is None:
        print(t,'decode fail'); continue
    try:
        j=json.loads(data.decode('utf-8'))
    except Exception as e:
        print(t,'json fail',e, data[:80]); continue
    fn='orig_sch_raw.json' if dt==1 else 'orig_pcb_raw.json'
    json.dump(j,open('D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/stage3/'+fn,'w',encoding='utf-8'),ensure_ascii=False)
    print(t,'docType',dt,'-> ',fn, type(j).__name__, list(j.keys())[:12] if isinstance(j,dict) else len(j))
