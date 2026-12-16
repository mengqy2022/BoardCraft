const friendlyName = '孟庆瑶-10887693A-STM32G474RET6开发板';
const projectName = 'BoardCraft_E_STM32G474_R1';
const uuid = await eda.dmt_Project.createProject(
  friendlyName,
  projectName,
  undefined,
  undefined,
  '初级考证题 STM32G474RET6 开发板复现；学习用途，非考试提交；桌面客户端半离线驱动',
  'eprj3'
);
if (!uuid) throw new Error('createProject returned undefined');
await eda.dmt_Project.waitForReady(uuid);
const boardName = await eda.dmt_Board.createBoard();
if (!boardName) throw new Error('createBoard returned undefined');
await eda.dmt_Project.waitForReady(uuid);
const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
const boards = await eda.dmt_Board.getAllBoardsInfo();
return { uuid, boardName, schs, pcbs, boards, current: await eda.dmt_Project.getCurrentProjectInfo() };
