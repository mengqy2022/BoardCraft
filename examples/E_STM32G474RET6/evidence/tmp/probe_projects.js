const teams = await eda.dmt_Team.getAllTeamsInfo();
const cur = await eda.dmt_Project.getCurrentProjectInfo();
const allDefault = await eda.dmt_Project.getAllProjectsUuid();
const allTeam = teams && teams.length ? await eda.dmt_Project.getAllProjectsUuid(teams[0].uuid) : [];
return { teams, cur, allDefault, allTeam };
