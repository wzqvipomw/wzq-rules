/**
* Sub-Store 节点重命名（改版）
* 输出格式：[ 机场名] 国旗 地区 IEPL/专线 倍率 #01
* 例：[ 良心云] 🇯🇵 日本 IEPL 0.5× #01
*
* 参数（Sub-Store 脚本参数，写在 # 后面）：
* name=机场名 强制指定机场名；不填则从原节点名的 [xxx] / 里提取
* clear=false 不清理信息节点（默认清理：到期/剩余/官网/客服等）
* nm=false 识别不出地区的节点直接删除（默认保留原名）
* flag=false 不加国旗（默认加）
* bl=false 不保留倍率（默认保留）
* blgd=false 不保留 IEPL/专线 等标签（默认保留）
* sort=false 不排序（默认整体排序：地区→标签→倍率从低到高→机场名，识别不出的放最后）
*
* 台湾误判修复：只认 台湾/台北/台中/台南/台东/新北/Taiwan/Taipei/TW(词边界)，
* 不再用单个「台」字匹配，名字里带「台」但不是台湾的节点不会被误判。
*
* 误删修复：备用/学术/官方/群/版本等词只在识别不出地区时才当信息节点清理，
* 带地区的真实节点（如「香港 备用」「日本 学术专线」）不再被删；
* 剩余流量/到期/过期等强信息词仍直接清理。印度尼西亚不再误判成印度。
*
* 2026-12-19 复查修复：「No.1/No.2」不再误判挪威（no 代码后跟数字时不算）；
* 「Using」这类带 sin 的英文词不再误判新加坡（SIN 只认独立代码，Singtel 单独认）；
* 「Box 2/Max 2」不再误读成 2× 倍率（x 前面是字母时不算倍率，x2/2x 仍认）；
* 新增「中国」地区（中国/大陆/回国/上海/北京等，🇨🇳），排在澳门之后；
* 中国的识别放在所有境外地区之后，「广州 日本」「深圳 香港」仍按境外目的地算。
*/

const inArg = typeof $arguments!== "undefined"? $arguments: {};

function boolArg(v, d = false) {
if (v === undefined || v === null) return d;
if (typeof v === "string") {
const s = v.trim();
if (s === "") return d;
if (/^(true|1|on|yes)$/i.test(s)) return true;
if (/^(false|0|off|no)$/i.test(s)) return false;
return d;
}
return!!v;
}

const clear = boolArg(inArg.clear, true);
const nm = boolArg(inArg.nm, true);
const addflag = boolArg(inArg.flag, true);
const bl = boolArg(inArg.bl, true);
const blgd = boolArg(inArg.blgd, true);
const FNAME = inArg.name == undefined? "": decodeURI(inArg.name);

// 地区表：[中文名, 国旗, 识别词...]，识别词按优先级从上到下匹配
const REGIONS = [
["香港", "🇭🇰", /香港|港深|深港|沪港|广港|陆港|呼港|京港|杭港|hong\s?kong|(?<![a-z])hk(?![a-z])|hkg/i],
["台湾", "🇨🇳", /台湾|台灣|台北|台中|台南|台东|新北|taiwan|taipei|(?<![a-z])tw(?![a-z])|tpe/i],
["澳门", "🇲🇴", /澳门|澳門|macao|macau|(?<![a-z])mo(?![a-z])/i],
["中国", "🇨🇳", /中国|中國|大陆|大陸|内地|回国|上海|北京|广州|深圳|成都|杭州|南京|武汉|西安|重庆|天津|苏州|青岛|厦门|长沙|郑州|东莞|佛山|宁波|合肥|昆明|福州|哈尔滨|沈阳|大连|济南|长春|石家庄|太原|南昌|贵阳|南宁|兰州|乌鲁木齐|呼和浩特|银川|西宁|海口|三亚|拉萨|china|mainland|shanghai|beijing|guangzhou|shenzhen|chengdu|hangzhou|(?<![a-z])cn(?![a-z])/i],
["日本", "🇯🇵", /日本|东京|大阪|大坂|京都|神奈川|琦玉|深日|沪日|广日|杭日|中日|辽日|japan|tokyo|osaka|(?<![a-z])jp(?![a-z])|nrt|hnd|kix/i],
["韩国", "🇰🇷", /韩国|韓國|首尔|首爾|春川|korea|seoul|(?<![a-z])kr(?![a-z])|icn/i],
["新加坡", "🇸🇬", /新加坡|狮城|坡县|深新|沪新|广新|singapore|singtel|(?<![a-z])sg(?![a-z])|(?<![a-z])sin(?![a-z])/i],
["美国", "🇺🇸", /美国|美东|美西|美中|美南|深美|沪美|广美|洛杉矶|圣何塞|硅谷|纽约|芝加哥|西雅图|波特兰|俄勒冈|united\s?states|america|los\s?angeles|san\s?jose|(?<![a-z])us(?![a-z])|usa|lax|sfo|jfk/i],
["英国", "🇬🇧", /英国|伦敦|united\s?kingdom|great\s?britain|london|(?<![a-z])uk(?![a-z])|(?<![a-z])gb(?![a-z])/i],
["德国", "🇩🇪", /德国|法兰克福|深德|沪德|滬德|germany|frankfurt|(?<![a-z])de(?![a-z])/i],
["法国", "🇫🇷", /法国|巴黎|france|paris|(?<![a-z])fr(?![a-z])/i],
["荷兰", "🇳🇱", /荷兰|阿姆斯特丹|netherlands|amsterdam|(?<![a-z])nl(?![a-z])/i],
["澳大利亚", "🇦🇺", /澳大利亚|澳洲|悉尼|墨尔本|土澳|深澳|沪澳|australia|sydney|(?<![a-z])au(?![a-z])/i],
["加拿大", "🇨🇦", /加拿大|多伦多|温哥华|canada|toronto|(?<![a-z])ca(?![a-z])/i],
["印度", "🇮🇳", /印度(?!尼西亚|尼)|孟买|india|mumbai|(?<![a-z])in(?![a-z])/i],
["泰国", "🇹🇭", /泰国|泰國|曼谷|thailand|bangkok|(?<![a-z])th(?![a-z])/i],
["越南", "🇻🇳", /越南|胡志明|vietnam|(?<![a-z])vn(?![a-z])/i],
["马来西亚", "🇲🇾", /马来西亚|马来|吉隆坡|malaysia|(?<![a-z])my(?![a-z])/i],
["菲律宾", "🇵🇭", /菲律宾|马尼拉|philippines|manila|(?<![a-z])ph(?![a-z])/i],
["印尼", "🇮🇩", /印尼|印度尼西亚|雅加达|indonesia|jakarta|(?<![a-z])id(?![a-z])/i],
["土耳其", "🇹🇷", /土耳其|伊斯坦布尔|turkey|istanbul|(?<![a-z])tr(?![a-z])/i],
["俄罗斯", "🇷🇺", /俄罗斯|莫斯科|russia|moscow|(?<![a-z])ru(?![a-z])/i],
["阿联酋", "🇦🇪", /阿联酋|迪拜|uae|dubai|(?<![a-z])ae(?![a-z])/i],
["瑞士", "🇨🇭", /瑞士|苏黎世|switzerland|zurich|(?<![a-z])ch(?![a-z])/i],
["瑞典", "🇸🇪", /瑞典|斯德哥尔摩|sweden|stockholm|(?<![a-z])se(?![a-z])/i],
["西班牙", "🇪🇸", /西班牙|马德里|spain|madrid|(?<![a-z])es(?![a-z])/i],
["意大利", "🇮🇹", /意大利|米兰|italy|milan|(?<![a-z])it(?![a-z])/i],
["波兰", "🇵🇱", /波兰|华沙|poland|warsaw|(?<![a-z])pl(?![a-z])/i],
["巴西", "🇧🇷", /巴西|圣保罗|brazil|(?<![a-z])br(?![a-z])/i],
["阿根廷", "🇦🇷", /阿根廷|argentina|(?<![a-z])ar(?![a-z])/i],
["墨西哥", "🇲🇽", /墨西哥|mexico|(?<![a-z])mx(?![a-z])/i],
["南非", "🇿🇦", /南非|south\s?africa|(?<![a-z])za(?![a-z])/i],
["新西兰", "🇳🇿", /新西兰|奥克兰|new\s?zealand|auckland|(?<![a-z])nz(?![a-z])/i],
["爱尔兰", "🇮🇪", /爱尔兰|都柏林|ireland|dublin|(?<![a-z])ie(?![a-z])/i],
["芬兰", "🇫🇮", /芬兰|赫尔辛基|finland|helsinki|(?<![a-z])fi(?![a-z])/i],
["挪威", "🇳🇴", /挪威|奥斯陆|norway|oslo|(?<![a-z])no(?![a-z])(?!\.?\s*\d)/i],
["丹麦", "🇩🇰", /丹麦|哥本哈根|denmark|copenhagen|(?<![a-z])dk(?![a-z])/i],
["奥地利", "🇦🇹", /奥地利|维也纳|austria|vienna|(?<![a-z])at(?![a-z])/i],
["比利时", "🇧🇪", /比利时|布鲁塞尔|belgium|brussels|(?<![a-z])be(?![a-z])/i],
["捷克", "🇨🇿", /捷克|布拉格|czech|prague|(?<![a-z])cz(?![a-z])/i],
["葡萄牙", "🇵🇹", /葡萄牙|里斯本|portugal|lisbon|(?<![a-z])pt(?![a-z])/i],
["希腊", "🇬🇷", /希腊|雅典|greece|athens|(?<![a-z])gr(?![a-z])/i],
["匈牙利", "🇭🇺", /匈牙利|布达佩斯|hungary|budapest|(?<![a-z])hu(?![a-z])/i],
["罗马尼亚", "🇷🇴", /罗马尼亚|布加勒斯特|romania|bucharest|(?<![a-z])ro(?![a-z])/i],
["乌克兰", "🇺🇦", /乌克兰|基辅|ukraine|kyiv|kiev|(?<![a-z])ua(?![a-z])/i],
["哈萨克斯坦", "🇰🇿", /哈萨克斯坦|阿拉木图|kazakhstan|(?<![a-z])kz(?![a-z])/i],
["巴基斯坦", "🇵🇰", /巴基斯坦|pakistan|(?<![a-z])pk(?![a-z])/i],
["孟加拉国", "🇧🇩", /孟加拉|bangladesh|(?<![a-z])bd(?![a-z])/i],
["斯里兰卡", "🇱🇰", /斯里兰卡|sri\s?lanka|(?<![a-z])lk(?![a-z])/i],
["尼泊尔", "🇳🇵", /尼泊尔|nepal|(?<![a-z])np(?![a-z])/i],
["柬埔寨", "🇰🇭", /柬埔寨|cambodia|(?<![a-z])kh(?![a-z])/i],
["老挝", "🇱🇦", /老挝|laos|(?<![a-z])la(?![a-z])/i],
["缅甸", "🇲🇲", /缅甸|myanmar|(?<![a-z])mm(?![a-z])/i],
["蒙古", "🇲🇳", /蒙古|mongolia|(?<![a-z])mn(?![a-z])/i],
["沙特阿拉伯", "🇸🇦", /沙特|saudi|(?<![a-z])sa(?![a-z])/i],
["以色列", "🇮🇱", /以色列|特拉维夫|israel|(?<![a-z])il(?![a-z])/i],
["埃及", "🇪🇬", /埃及|开罗|egypt|cairo|(?<![a-z])eg(?![a-z])/i],
["尼日利亚", "🇳🇬", /尼日利亚|nigeria|(?<![a-z])ng(?![a-z])/i],
["智利", "🇨🇱", /智利|chile|(?<![a-z])cl(?![a-z])/i],
["哥伦比亚", "🇨🇴", /哥伦比亚|colombia|(?<![a-z])co(?![a-z])/i],
["秘鲁", "🇵🇪", /秘鲁|peru|(?<![a-z])pe(?![a-z])/i],
["冰岛", "🇮🇸", /冰岛|iceland|(?<![a-z])is(?![a-z])/i],
];

// 中国排在澳门之后（排序位置），但识别时放最后：
// 「广州 日本」「深圳 香港」这类入口在大陆、出口在境外的节点，按境外目的地算。
const CHINA_IDX = REGIONS.findIndex((r) => r[0] === "中国");

// 标签：[输出, 识别正则]，可同时保留多个
const TAGS = [
["IEPL", /iepl|i-e-p-l/i],
["IPLC", /iplc|i-p-l-c/i],
["专线", /专线/],
["DL", /ˣ²|ˣ³|ˣ⁴|ˣ⁵|ˣ⁶|ˣ⁷|ˣ⁸|ˣ⁹|ˣ¹⁰/],
["核心", /核心|kern/i],
["边缘", /边缘|edge/i],
["高级", /高级|\bpro\b/i],
["标准", /标准|\bstd\b/i],
["实验", /实验|\bexp\b/i],
["商宽", /商宽|\bbiz\b/i],
["家宽", /家宽|家庭宽带|住宅|\bfam\b/i],
["Game", /游戏|game/i],
["GPT", /\bgpt\b/i],
["UDP", /\budp\b/i],
["CF", /cloudflare/i],
["LB", /\blb\b/i],
["优选", /优选/],
["自建", /自建/],
["备用", /备用/],
["学术", /学术/],
];

// 强信息词：带不带地区都清理（流量/到期类通知节点）
const strongclear =
/(剩余流量|流量剩余|已用流量|到期|有效期|过期|\bUSED\b|\bTOTAL\b|\bEXPIRE\b|\bEMAIL\b)/i;
// 弱信息词：只有识别不出地区时才清理，避免误删「香港 备用」这类真实节点
const weakclear =
/(套餐|版本|失联|官方|官网|网址|备用|群|客服|网站|获取|订阅|下次|官址|联系|邮箱|工单|学术|\bUSE\b)/i;

function airportOf(name) {
if (FNAME) return FNAME;
const m = name.match(/^\s*[\[\u3010]\s*([^\]\u3011]+?)\s*[\]\u3011]/);
return m? m[1].trim(): "";
}

function multiplierOf(name) {
const m =
name.match(/(\d+(?:\.\d+)?)\s*(?:×|x|倍)/i) ||
name.match(/(?:倍率|×|(?<![a-z])x)\s*(\d+(?:\.\d+)?)/i);
if (!m) return "";
const v = parseFloat(m[1]);
if (!isFinite(v) || v === 1) return "";
return String(v) + "×";
}

function operator(pro) {
let list = pro.slice();

if (clear) list = list.filter((e) => {
if (strongclear.test(e.name)) return false;
if (weakclear.test(e.name) && !REGIONS.some((r) => r[2].test(e.name))) return false;
return true;
});

list.forEach((e, idx) => {
const orig = e.name;
const airport = airportOf(orig);
let regionIdx = REGIONS.findIndex((r, i) => i !== CHINA_IDX && r[2].test(orig));
if (regionIdx < 0 && REGIONS[CHINA_IDX][2].test(orig)) regionIdx = CHINA_IDX;
const hit = regionIdx >= 0 ? REGIONS[regionIdx] : null;

if (!hit) {
if (!nm) e.name = null;
else { e._keepOriginal = true; e._sort = [9999, 99, 1, airport, idx]; }
return; // nm 时保留原名，不参与编号，排序放最后
}

const tagHits = blgd ? TAGS.map((t, i) => [t[0], i]).filter((t) => TAGS[t[1]][1].test(orig)) : [];
const tags = tagHits.map((t) => t[0]);
const mult = bl? multiplierOf(orig): "";
const multVal = mult ? parseFloat(mult) : 1;
const tagRank = tagHits.length ? tagHits[0][1] : 99;
e._sort = [regionIdx, tagRank, multVal, airport, idx];

const parts = [];
if (airport) parts.push("[ " + airport + " ]");
if (addflag) parts.push(hit[1]);
parts.push(hit[0]);
parts.push(...tags);
if (mult) parts.push(mult);
e.name = parts.join(" ");
});

list = list.filter((e) => e.name!== null);

// 整体排序：地区（按地区表顺序）→ 标签（IEPL/专线等靠前）→ 倍率从低到高 → 机场名；识别不出的放最后
if (boolArg(inArg.sort, true)) {
list.sort((a, b) => {
const sa = a._sort || [9999, 99, 1, "", 0];
const sb = b._sort || [9999, 99, 1, "", 0];
return sa[0] - sb[0] || sa[1] - sb[1] || sa[2] - sb[2] || String(sa[3]).localeCompare(String(sb[3]), "zh") || sa[4] - sb[4];
});
}
list.forEach((e) => delete e._sort);

// 同名编号 #01 #02...
const counts = {};
list.forEach((e) => {
if (e._keepOriginal) { delete e._keepOriginal; return; }
counts[e.name] = (counts[e.name] || 0) + 1;
e.name = `${e.name} #${String(counts[e.name]).padStart(2, "0")}`;
});

return list;
}
