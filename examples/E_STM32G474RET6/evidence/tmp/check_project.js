const cur = await eda.dmt_Project.getCurrentProjectInfo();
const all = await eda.dmt_Project.getAllProjectsUuid();
return { cur, all, schs: await eda.dmt_Schematic.getAllSchematicsInfo(), pcbs: await eda.dmt_Pcb.getAllPcbsInfo(), boards: await eda.dmt_Board.getAllBoardsInfo() };
