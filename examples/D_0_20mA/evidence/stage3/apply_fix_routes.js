// 例子D PCB 补线（闭合 VBUS/+3V3/+12V，23 条飞线）
const ROUTES=[{"net": "VBUS", "layer": 1, "w": 20.0, "path": [[600.14, 1477.31], [628.08, 1477.31]], "len": 27.936499999999995, "idx": 0}, {"net": "VBUS", "layer": 1, "w": 20.0, "path": [[597.98, 1666.92], [626.98, 1666.92]], "len": 28.995700000000042, "idx": 1}, {"net": "VBUS", "layer": 1, "w": 20.0, "path": [[754.99, 1169.87], [725.0, 1169.87]], "len": 29.993199999999973, "idx": 2}, {"net": "VBUS", "layer": 1, "w": 20.0, "path": [[755.32, 1090], [755.32, 1169.87], [754.99, 1169.87]], "len": 79.86597476385035, "idx": 3}, {"net": "VBUS", "layer": 1, "w": 20.0, "path": [[565.34, 1666.79], [645.0, 1665.0], [715.0, 1735.0], [805.0, 1735.0], [830.0, 1710.0], [830.0, 1665.0], [815.0, 1650.0], [815.0, 1525.0], [810.0, 1520.0], [810.0, 1515.0], [805.0, 1510.0], [635.0, 1510.0], [630.0, 1505.0], [620.0, 1505.0], [595.0, 1480.0], [565.34, 1477.81]], "len": 188.97999999999996, "idx": 4}, {"net": "VBUS", "layer": 1, "w": 20.0, "path": [[725.0, 1169.87], [725.0, 1245.0], [690.0, 1280.0], [690.0, 1330.0], [695.0, 1335.0], [695.0, 1340.0], [715.0, 1360.0], [725, 1362.56]], "len": 192.69470000583837, "idx": 5}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[2017.12, 971.93], [1997.44, 971.93]], "len": 19.679999999999893, "idx": 6}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[2036.81, 971.93], [2056.49, 971.93]], "len": 19.680000000000177, "idx": 7}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[2036.81, 971.93], [2017.12, 971.93]], "len": 19.68999999999994, "idx": 8}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[2046.65, 1025], [2015, 1025]], "len": 31.653499999999894, "idx": 9}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[1085, 1505], [1085, 1540], [1067.44, 1540]], "len": 39.15805919603262, "idx": 10}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[995, 930], [1040, 930]], "len": 45, "idx": 11}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[1067.44, 1690], [1067.44, 1735], [1080, 1735]], "len": 46.7199486301087, "idx": 12}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[2017.12, 971.93], [2017.12, 1025], [2015, 1025]], "len": 53.11046861260037, "idx": 13}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[1000, 822.56], [1000, 930], [995, 930]], "len": 107.556281081116, "idx": 14}, {"net": "+3V3", "layer": 1, "w": 20.0, "path": [[1067.44, 1540], [1045.0, 1560.0], [925.0, 1560.0], [920.0, 1565.0], [920.0, 1570.0], [915.0, 1575.0], [915.0, 1655.0], [920.0, 1660.0], [920.0, 1665.0], [925.0, 1670.0], [1025.0, 1670.0], [1030.0, 1675.0], [1040.0, 1675.0], [1045.0, 1680.0], [1050.0, 1680.0], [1055.0, 1685.0], [1060.0, 1685.0], [1067.44, 1690]], "len": 150, "idx": 15}, {"net": "+3V3", "layer": 2, "w": 20.0, "path": [[1040, 930], [1040.0, 1010.0], [1045.0, 1015.0], [1045.0, 1345.0], [1065.0, 1365.0], [1065.0, 1430.0], [1070.0, 1435.0], [1070.0, 1475.0], [1075.0, 1480.0], [1075.0, 1485.0], [1080.0, 1490.0], [1080.0, 1500.0], [1085, 1505]], "len": 576.7581815631228, "idx": 16}, {"net": "+12V", "layer": 1, "w": 20.0, "path": [[2855, 1148.89], [2855, 1175]], "len": 26.10510000000005, "idx": 17}, {"net": "+12V", "layer": 1, "w": 20.0, "path": [[2845, 1449.38], [2845, 1480]], "len": 30.623099999999965, "idx": 18}, {"net": "+12V", "layer": 1, "w": 20.0, "path": [[2217.36, 1575], [2250.65, 1575]], "len": 33.29810000000009, "idx": 19}, {"net": "+12V", "layer": 1, "w": 20.0, "path": [[2250.65, 1575], [2285, 1575]], "len": 34.34619999999995, "idx": 20}, {"net": "+12V", "layer": 2, "w": 20.0, "path": [[2845, 1449.38], [2845.0, 1425.0], [2850.0, 1420.0], [2850.0, 1180.0], [2855, 1175]], "len": 274.5590706088765, "idx": 21}, {"net": "+12V", "layer": 2, "w": 20.0, "path": [[2217.36, 1575], [2080.0, 1575.0], [1810.0, 1305.0], [1390.0, 1305.0], [1385.0, 1300.0], [1380, 1300]], "len": 881.3566635151118, "idx": 22}];
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const before=(await eda.pcb_PrimitiveLine.getAll()).length;
const ok=[],fail=[];
for(const rt of ROUTES){
  let segOk=0, segFail=0;
  for(let j=0;j<rt.path.length-1;j++){
    const a=rt.path[j], b=rt.path[j+1];
    if(Math.abs(a[0]-b[0])<1e-6 && Math.abs(a[1]-b[1])<1e-6) continue;
    try{ const o=await eda.pcb_PrimitiveLine.create(rt.net, rt.layer, a[0],a[1], b[0],b[1], rt.w, false); if(o)segOk++; else segFail++; }
    catch(e){ segFail++; if(fail.length<12) fail.push('#'+rt.idx+' '+rt.net+' ('+a[0]+','+a[1]+')->('+b[0]+','+b[1]+') '+String(e).slice(0,90)); }
  }
  ok.push(rt.net+' #'+rt.idx+' seg'+segOk+(segFail?('/fail'+segFail):''));
}
await new Promise(r=>setTimeout(r,2000));
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){}
await new Promise(r=>setTimeout(r,2000));
const drc=await eda.pcb_Drc.check(true,false,true);
let items=0; const det=[];
for(const g of drc){ for(const it of (g.list||[])){ for(const e of (it.list||[])){ items++;
  const edd=(e.explanation||{}).errData||{}; det.push({g:g.name,t:e.errorObjType,o1:edd.obj1Suffix||(e.obj1&&e.obj1.suffix),o2:edd.obj2Suffix||(e.obj2&&e.obj2.suffix),net:edd.net,pos:edd.position}); } } }
const after=(await eda.pcb_PrimitiveLine.getAll()).length;
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rl=await eda.pcb_Document.getRatlines();
return {before,after,ok,fail,drcGroups:drc.length,drcItems:items,det,ratlines:(rl&&rl.items&&rl.items.length)||0};