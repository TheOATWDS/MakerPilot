const state = await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:10000});
if (!state.ok) throw Error("原理图未就绪");
const file = await eda.sch_ManufactureData.getNetlistFile("JLCEDA");
const n = JSON.parse(await file.text());
const rows = [];
for (const c of Object.values(n.components)) {
  if (!c.props.Designator || !c.pinInfoMap) throw Error("未支持的器件格式");
  for (const pin of Object.values(c.pinInfoMap))
    rows.push([c.props.Designator, pin.number, pin.name, pin.net || null]);
}
if (!rows.length) throw Error("未读到引脚");
return rows;
