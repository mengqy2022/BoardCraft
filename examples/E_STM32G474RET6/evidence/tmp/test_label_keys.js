const all=await eda.sch_PrimitiveAttribute.getAll();
const spi=(all||[]).filter(a=>a.getState_Value&&a.getState_Value()==='SPI_CS');
return {total:(all||[]).length, spiCount:spi.length, sample:spi.slice(0,3).map(a=>({pid:a.getState_PrimitiveId(),key:a.getState_Key(),value:a.getState_Value(),x:a.getState_X(),y:a.getState_Y(),type:a.getState_PrimitiveType()}))};
