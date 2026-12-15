const image = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(__CLI__.args.tabId);
if (!image) throw new Error('NO_IMAGE');
const buf = await image.arrayBuffer();
let s = '';
const bytes = new Uint8Array(buf);
for (let i = 0; i < bytes.length; i += 8192) {
  s += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192));
}
return { mime: image.type, size: image.size, data: btoa(s) };
