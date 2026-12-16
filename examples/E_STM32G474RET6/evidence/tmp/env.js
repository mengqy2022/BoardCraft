return {
  version: eda.sys_Environment.getEditorCurrentVersion(),
  isClient: eda.sys_Environment.isClient(),
  isHalfOffline: eda.sys_Environment.isHalfOfflineMode(),
  projects: await eda.sys_FileSystem.getProjectsPaths(),
  edaPath: await eda.sys_FileSystem.getEdaPath(),
  libs: await eda.sys_FileSystem.getLibrariesPaths()
};
