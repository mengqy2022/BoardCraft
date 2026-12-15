const ID={projectId:'18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461',schematicName:'Schematic1',pageName:'P1'};
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "TYPE-C接口", "x": 65, "y": 555});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "DC-DC升压电路", "x": 320, "y": 660});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "LDO降压电路", "x": 320, "y": 545});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "USB转串口电路", "x": 600, "y": 665});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "OLED显示屏幕", "x": 595, "y": 545});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "分立器件电流输出电路", "x": 880, "y": 545});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "主控电路", "x": 155, "y": 205});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "功能按键", "x": 425, "y": 365});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "晶振电路", "x": 420, "y": 195});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "集成芯片电流输出电路", "x": 805, "y": 200});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "集成芯片", "x": 900, "y": 225});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "电压采集电路", "x": 135, "y": 15});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "ADC", "x": 20, "y": 80});
await eda.sch_SourcePrimitiveText.add({"projectId": "18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461", "schematicName": "Schematic1", "pageName": "P1", "text": "M3螺丝孔", "x": 370, "y": 20});

await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {stage:"01-texts", ok:true};
