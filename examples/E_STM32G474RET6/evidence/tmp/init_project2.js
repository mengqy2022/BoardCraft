const uuid = await eda.dmt_Project.createProject(
  '孟庆瑶-10887693A-STM32G474RET6开发板',
  'BoardCraft_E_STM32G474_R1',
  undefined,
  undefined,
  '初级考证题 STM32G474RET6 开发板复现；学习用途，非考试提交',
  'eprj3'
);
if (!uuid) throw new Error('createProject returned undefined');
const opened = await eda.dmt_Project.openProject(uuid);
await new Promise(r => eda.sys_Timer.setTimeoutTimer('wait-open-' + Math.random(), 2000, r));
await eda.dmt_Project.waitForReady(uuid);
const boardName = await eda.dmt_Board.createBoard();
return {
  uuid, opened, boardName,
  cur: await eda.dmt_Project.getCurrentProjectInfo(),
  schs: await eda.dmt_Schematic.getAllSchematicsInfo(),
  pcbs: await eda.dmt_Pcb.getAllPcbsInfo(),
  boards: await eda.dmt_Board.getAllBoardsInfo()
};
