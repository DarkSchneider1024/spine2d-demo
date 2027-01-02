// 在 node 裡用官方 Spine 執行檔（spine-player 內附的 spine-core 4.2）讀骨架、算每格的頂點
const vm = require('vm'), fs = require('fs');
function loadSpine(lib) {
  const src = fs.readFileSync(lib, 'utf8'); const ctx = { console, navigator: { userAgent: '' }, document: { createElement: () => ({ getContext: () => null, style: {} }) }, self: {} }; ctx.window = ctx; ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(src + ';this.spine=spine;', ctx); return ctx.spine;
}
module.exports = { loadSpine };
