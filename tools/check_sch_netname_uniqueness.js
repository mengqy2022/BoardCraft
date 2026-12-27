// boardcraft-contest / CERT-SCH-07 校验器
// 用法：lceda-pro invoke --session <id> --code-file tools/check_sch_netname_uniqueness.js \
//        --args '{"tabId":"<图页 tabId>"}' --timeout 180000
// 判据：每根 WIRE 组在画布层恰好 1 个 key='Name' 网名属性；DRC 中 ONENETNAME=0。
// 注意：本脚本只读取画布，不修改工程；返回 ok:true 仅表示脚本执行完成，业务判据看 value.pass。
const args = __CLI__.args || {};
const tabId = args.tabId;
if (!tabId) throw new Error('缺少 tabId：先打开目标图页并传入其 tabId');

await eda.dmt_EditorControl.activateDocument(tabId);
await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 30000 });

const wires = await eda.sch_PrimitiveWire.getAll();
const bad = [];
const dist = {};
const netNames = new Set();
for (const w of wires) {
  const n = w.getState_Net();
  if (typeof n === 'string' && n) netNames.add(n);
  const wid = w.getState_PrimitiveId();
  const ids = await eda.sch_PrimitiveAttribute.getAllPrimitiveId(wid);
  const attrs = ids && ids.length ? await eda.sch_PrimitiveAttribute.get(ids) : [];
  const names = (Array.isArray(attrs) ? attrs : [attrs])
    .filter(a => a && a.getState_Key && a.getState_Key() === 'Name')
    .map(a => a.getState_Value());
  const k = String(names.length);
  dist[k] = (dist[k] || 0) + 1;
  if (names.length !== 1) bad.push({ wireId: wid, net: w.getState_Net(), names });
}

const drcRaw = await eda.sch_Drc.check(true, false, true);
const drc = Array.isArray(drcRaw) ? drcRaw : [];
const oneNetName = drc.filter(x => x.rule === 'ONENETNAME').length;
return {
  pass: bad.length === 0 && oneNetName === 0,
  wireCount: wires.length,
  netNames: [...netNames].sort(),
  nameCountDistribution: dist,
  badWires: bad,
  drcTotal: drc.length,
  onenetname: oneNetName,
  hint: bad.length
    ? '对每个多余 Name 属性调用 sch_SourcePrimitiveAttribute.removeNetLabel；需要改名用 updateNetLabel；改完 waitForAllDocsConsistent 再复查'
    : '网名唯一性通过；继续按 CERT-SCH-05 处理其余 warn'
};
