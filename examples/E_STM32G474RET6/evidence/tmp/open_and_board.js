const uuid = '854a3cb86c0de82f8ac01d7852dc8262f70eb9a6106261e3b8fd7162524dbb7e';
const opened = await eda.dmt_Project.openProject(uuid);
await new Promise(r => eda.sys_Timer.setTimeoutTimer('w' + Math.random(), 2000, r));
await eda.dmt_Project.waitForReady(uuid);
let boardName = await eda.dmt_Board.createBoard();
if (!boardName) { await new Promise(r => eda.sys_Timer.setTimeoutTimer('w2' + Math.random(), 1500, r)); boardName = await eda.dmt_Board.createBoard(); }
await eda.dmt_Project.waitForReady(uuid);
const b2 = await eda.dmt_Board.getAllBoardsInfo();
const s2 = await eda.dmt_Schematic.getAllSchematicsInfo();
const p2 = await eda.dmt_Pcb.getAllPcbsInfo();
return { opened, boardName, boards: b2, schs: s2, pcbs: p2, cur: await eda.dmt_Project.getCurrentProjectInfo() };
