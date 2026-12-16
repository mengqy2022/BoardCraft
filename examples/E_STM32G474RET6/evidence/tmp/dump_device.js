const r = await eda.lib_Device.getByLcscIds('C521608');
return { topKeys: Object.keys(r||{}), full: r };
