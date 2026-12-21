/* TSJ AI list retrieval: query -> filters -> matching items from
   chat-search-index.json. Pure functions, no DOM, no network. Browser:
   window.TSJQuery (loaded by tsj-chat.js). Node: require() (tests). */
(function(root){
'use strict';
var BASE = 'https://www.topsarkarijobs.com';
var PAGE_SIZE = 10;

/* [code, label, query regex, item regex] */
var STATES = [
  ['uttar-pradesh','Uttar Pradesh',/uttar\s*pradesh|उत्तर\s*प्रदेश|यूपी|(^|[^a-z])u\.?p\.?(?![a-z-])(?!\s*to\b)/i, /uttar[\s-]*pradesh|\bUP(?![a-z-])|\b(?:UPPSC|UPSSSC|UPPRPB|UPPBPB|UPPCL|UPSESSB|UPTET|UPMSP|AKTU)\b/],
  ['bihar','Bihar',/bihar|बिहार/i, /bihar|\b(?:BPSC|BSSC|BPSSC|CSBC|BTSC)\b/i],
  ['rajasthan','Rajasthan',/rajasthan|राजस्थान/i, /rajasthan|\b(?:RPSC|RSMSSB|RSSB)\b/i],
  ['madhya-pradesh','Madhya Pradesh',/madhya\s*pradesh|मध्य\s*प्रदेश|(^|[^a-z])m\.?p\.?(?![a-z])/i, /madhya[\s-]*pradesh|\b(?:MPPSC|MPESB|MPPEB)\b|\bMP\b/i],
  ['haryana','Haryana',/haryana|हरियाणा/i, /haryana|\b(?:HSSC|HPSC|HTET)\b/i],
  ['delhi','Delhi',/delhi|दिल्ली/i, /delhi|\b(?:DSSSB)\b/i],
  ['jharkhand','Jharkhand',/jharkhand|झारखंड/i, /jharkhand|\b(?:JPSC|JSSC)\b/i],
  ['uttarakhand','Uttarakhand',/uttarakhand|उत्तराखंड/i, /uttarakhand|\b(?:UKPSC|UKSSSC|UKMSSB)\b/i],
  ['punjab','Punjab',/punjab(?!\s*national)|पंजाब/i, /punjab(?![\s-]*(national|and[\s-]*sind))|\b(?:PPSC|PSSSB)\b/i],
  ['himachal-pradesh','Himachal Pradesh',/himachal|हिमाचल/i, /himachal|\b(?:HPPSC|HPRCA|HPSSC)\b/i],
  ['chhattisgarh','Chhattisgarh',/chhattisgarh|छत्तीसगढ़/i, /chhattisgarh|\b(?:CGPSC|CGVYAPAM|CGSSB)\b/i],
  ['maharashtra','Maharashtra',/maharashtra|महाराष्ट्र/i, /maharashtra|\bmumbai\b|\bpune\b/i],
  ['gujarat','Gujarat',/gujarat|गुजरात/i, /gujarat|\b(?:GPSC|GSSSB|OJAS)\b/i],
  ['west-bengal','West Bengal',/west\s*bengal|bengal|पश्चिम\s*बंगाल/i, /west[\s-]*bengal|\b(?:WBPSC|WBSSC|WBPRB)\b/i],
  ['odisha','Odisha',/odisha|orissa|ओडिशा/i, /odisha|\b(?:OPSC|OSSC|OSSSC)\b/i],
  ['tamil-nadu','Tamil Nadu',/tamil\s*nadu|तमिलनाडु/i, /tamil[\s-]*nadu|\b(?:TNPSC|TNRD|TNUSRB)\b/i],
  ['karnataka','Karnataka',/karnataka|कर्नाटक/i, /karnataka|\b(?:KPTCL|KSP)\b|bengaluru/i],
  ['kerala','Kerala',/kerala|केरल/i, /kerala/i],
  ['andhra-pradesh','Andhra Pradesh',/andhra|आंध्र/i, /andhra|\bAPPSC\b/i],
  ['telangana','Telangana',/telangana|तेलंगाना/i, /telangana|\b(?:TSPSC|TGPSC)\b|hyderabad/i],
  ['assam','Assam',/assam|असम/i, /assam\b(?!\s*rifles)/i],
  ['jk','Jammu & Kashmir',/jammu|kashmir|\bj\s*&\s*k\b|\bjk\b|जम्मू/i, /jammu|kashmir|\b(?:JKPSC|JKSSB)\b/i],
  ['goa','Goa',/\bgoa\b|गोवा/i, /\bgoa\b/i],
  ['chandigarh','Chandigarh',/chandigarh|चंडीगढ़/i, /chandigarh/i],
  ['manipur','Manipur',/manipur/i, /manipur/i],
  ['meghalaya','Meghalaya',/meghalaya/i, /meghalaya/i],
  ['mizoram','Mizoram',/mizoram/i, /mizoram/i],
  ['nagaland','Nagaland',/nagaland/i, /nagaland/i],
  ['tripura','Tripura',/tripura/i, /tripura/i],
  ['sikkim','Sikkim',/sikkim/i, /sikkim/i],
  ['arunachal-pradesh','Arunachal Pradesh',/arunachal/i, /arunachal/i],
  ['puducherry','Puducherry',/puducherry|pondicherry/i, /puducherry|pondicherry/i],
];

/* [key, label, query regex, item regex] */
var DEPTS = [
  ['police','Police',/police|पुलिस/i, /police|constable|\b(?:UPPRPB|UPPBPB|TNUSRB|CSBC)\b/i],
  ['railway','Railway',/railway|rail\b|\brrb\b|\brrc\b|रेलवे/i, /railway|\b(?:RRB|RRC|IRCTC|RITES)\b|metro rail/i],
  ['bank','Bank',/\bbank\w*|बैंक/i, /\bbank\b|banking|\b(?:IBPS|SBI|RBI|NABARD)\b/i],
  ['teaching','Teaching',/teacher|teaching|shikshak|शिक्षक/i, /teacher|lecturer|professor|faculty|\b(?:TET|CTET|TGT|PGT)\b/i],
  ['defence','Defence',/army|navy|air\s*force|defen[cs]e|agniveer|सेना/i, /\barmy\b|\bnavy\b|air[\s-]*force|defen[cs]e|agniveer|coast guard|\b(?:BSF|CRPF|CISF|ITBP|SSB|DRDO)\b/i],
  ['medical','Medical',/medical|health|nurs\w*|hospital|नर्स|स्वास्थ्य/i, /medical|health|nurs|hospital|\b(?:AIIMS|NHM|CHO|ANM|GNM)\b/i],
  ['ssc','SSC',/\bssc\b/i, /\bSSC\b|staff selection commission/i],
  ['upsc','UPSC',/\bupsc\b/i, /\bUPSC\b|union public service/i],
  ['postal','Post Office',/post\s*office|postal|\bgds\b|डाक/i, /post office|postal|india post|\bGDS\b|gramin dak/i],
];

/* [qual tags, label, query regex, section slug] */
var QUALS = [
  [['10TH_Pass'],'10th Pass',/\b10\s*(th|वीं)|\b10\s*(pass|paas)\b|\bmatric\b|दसवीं|\bdas[vw]i[nm]?\b|high\s*school/i,'10th-pass-jobs'],
  [['8TH_Pass'],'8th Pass',/\b8\s*(th|वीं)|\b8\s*(pass|paas)\b|आठवीं|\baa?th[vw]i[nm]?\b/i,'8th-pass'],
  [['12TH_Pass','Intermediate'],'12th Pass',/\b12\s*(th|वीं)|\b12\s*(pass|paas)\b|10\+2|\bintermediate\b|\bhsc\b|बारहवीं|\bbar(ah)?[vw]i[nm]?\b/i,'12th-pass-jobs'],
  [['ITI'],'ITI',/\biti\b|आईटीआई/i,'iti-jobs'],
  [['Diploma'],'Diploma',/\bdiploma\b|डिप्लोमा/i,'diploma-jobs'],
  [['B_Tech_BE'],'B.Tech / B.E.',/\bb\.?\s?tech\b|\bb\.e\b|\bengineering\b|इंजीनियर/i,'btech-jobs'],
  [['Any_Post_Graduate','Any_Masters_Degree'],'Post Graduate',/post[\s-]*graduat\w*|\bpg\b|\bmasters?\b|स्नातकोत्तर|\bsnatakott?ar\b/i,'post-graduation-jobs'],
  [['Any_Graduate','Any_Bachelors_Degree','B_A','B_Com','B_Sc'],'Graduate',/(^|[^a-z-])graduat(e|ion)\b(?![\s-]*post)|\bsnatak\b|स्नातक(?!ोत्तर)|\bb\.?a\.?\s*(pass)?\b|\bb\.?\s?com\b|\bb\.?\s?sc\b/i,'graduation-jobs'],
  [['B_Ed'],'B.Ed',/\bb\.?\s?ed\b/i,null],
  [['MBA_PGDM'],'MBA',/\bmba\b|\bpgdm\b/i,null],
  [['MCA'],'MCA',/\bmca\b/i,null],
  [['LLB','LLM'],'LLB',/\bll[bm]\b/i,null],
  [['MBBS'],'MBBS',/\bmbbs\b/i,null],
  [['GNM','ANM'],'GNM / ANM',/\bgnm\b|\banm\b/i,null],
];

/* [type, label, query regex, section slug] — first hit wins */
var TYPES = [
  ['admit','Admit Card',/admit\s*cards?|hall\s*ticket|प्रवेश\s*पत्र|एडमिट\s*कार्ड/i,'admit-card'],
  ['answer','Answer Key',/answer\s*keys?|उत्तर\s*कुंजी|आंसर\s*की/i,'answer-key'],
  ['syllabus','Syllabus',/syllabus|exam\s*pattern|सिलेबस|पाठ्यक्रम/i,'syllabus'],
  ['result','Result',/\bresults?\b|merit\s*list|cut[\s-]*off|\bparinam\b|रिजल्ट|परिणाम/i,'results'],
  ['admission','Admission',/admissions?|counsell?ing|दाखिला|एडमिशन/i,'admissions'],
  ['scheme','Yojana',/yojana|yojna|\bschemes?\b|योजना/i,'govt-scheme-yojna'],
  ['job','Jobs',/\bjobs?\b|vacanc(y|ies)|recruitment|bharti|naukri|नौकरी|भर्ती|नौकरियां/i,'latest-jobs'],
];

var QUESTION_RE = /\b(kaise|how|kab|when|kitn[aei]|eligibility|yogyata|salary|vetan|pay\s*scale|fees?|age\s*limit|process|documents?|kyun?|why|difference|kya\s+(hota|hai)|what\s+is)\b|कैसे|कब\s|कितन|वेतन|सैलरी|फीस|आयु\s*सीमा|प्रक्रिया|दस्तावेज|क्यों|क्या\s+(है|होता)/i;

var STOP = {};
('a an the of in on for to is are am and or me my i ke ki ka ko se hai hain hu hoon ho kya koi kaun kon konsi konsa '+
 'please plz pls batao bataye batayein bataiye dikhao dikhaye dikhaiye chahiye chaiye do de dijiye bhejo liye lie wala wali wale '+
 'mujhe muje hamein sabhi sab saari sari all list show tell give find want need new latest abhi aaj current active upcoming '+
 'govt government sarkari sarkaari job jobs naukri bharti vacancy vacancies recruitment notification notifications form forms online apply '+
 'pass paas passed qualification qualified candidate candidates link links detail details update updates exam card cards key keys '+
 'post posts department vibhag state india top best nikli aayi ayi open hui hua mil milegi sakti sakta '+
 'mere profile age umar saal year years category general obc sc st ews na matching suggest karein kare karo hisab hisaab sir ji bhai '+
 'board ssc hsc class up mp jk').split(' ').forEach(function(w){ STOP[w] = 1; });
var ALIASES = {sipahi:'constable', shikshak:'teacher', daroga:'inspector', anganbadi:'anganwadi', angwanwadi:'anganwadi', aanganwadi:'anganwadi'};

function parse(query){
  var q = String(query || '').slice(0, 800);
  var rest = q;
  var out = {ql:[], qlabel:[], section:null, st:null, dp:null, ty:null, kw:[], age:null};
  function take(re){
    if(!re.test(rest)) return false;
    rest = rest.replace(new RegExp(re.source, re.flags.replace('g','') + 'g'), ' ');
    return true;
  }
  TYPES.forEach(function(t){
    if(take(t[2]) && !out.ty){ out.ty = t[0]; out.tlabel = t[1]; out.tsection = t[3]; }
  });
  QUALS.forEach(function(x){
    if(take(x[2])){ out.ql = out.ql.concat(x[0]); out.qlabel.push(x[1]); out.section = out.section || x[3]; }
  });
  for(var i=0;i<STATES.length;i++){ if(take(STATES[i][2])){ out.st = STATES[i]; break; } }
  for(var j=0;j<DEPTS.length;j++){ if(take(DEPTS[j][2])){ out.dp = DEPTS[j]; break; } }
  var age = /\b(?:age|umar|umr)\D{0,6}(\d{2})\b|\b(\d{2})\s*(?:saal|sal|years?|yrs?)\b/i.exec(q);
  if(age){ var n = +(age[1] || age[2]); if(n >= 14 && n <= 70) out.age = n; }
  (rest.toLowerCase().match(/[a-z][a-z0-9]+/g) || []).forEach(function(w){
    w = ALIASES[w] || w;
    if(!STOP[w] && out.kw.indexOf(w) === -1) out.kw.push(w);
  });
  out.hasFilter = !!(out.ty || out.ql.length || out.st || out.dp);
  out.question = QUESTION_RE.test(q);
  // A list request is answered from the index alone; anything else goes to the LLM.
  out.list = out.hasFilter && !out.question && out.kw.length <= 3;
  return out;
}

function prepare(items){
  items.forEach(function(it, i){
    if(it._h !== undefined) return;
    var text = (it.t || '') + ' ' + (it.o || '') + ' ' + (it.l || '');
    it._h = ((it.t || '') + ' ' + (it.o || '')).toLowerCase();
    it._i = i;
    it._st = STATES.filter(function(s){ return s[3].test(text); }).map(function(s){ return s[0]; });
    it._dp = DEPTS.filter(function(d){ return d[3].test(text); }).map(function(d){ return d[0]; });
  });
  return items;
}

function today(){
  var d = new Date(Date.now() + 19800000); // IST
  return d.toISOString().slice(0, 10);
}

var HUB_TYPES = {tool:1, section:1, state:1, district:1};

/* All matching items, active (nearest last date) first, then undated newest
   first. Jobs/admissions past their last date are counted, not listed. */
function filter(items, p, day){
  day = day || today();
  prepare(items);
  var type = p.ty || 'job';
  var datable = type === 'job' || type === 'admission';
  // Results/admit cards carry no qualification tags: match the words instead.
  var qlWords = (!datable && p.ql.length) ? p.qlabel[0].toLowerCase().split(' ')[0] : null;
  var kwRes = p.kw.map(function(w){ return new RegExp('(^|[^a-z0-9])' + w); });
  var expired = 0;
  var hits = items.filter(function(it){
    if(HUB_TYPES[it.ty]) return false;
    var ty = it.ty || 'job';
    if(type === 'admission'){
      if(ty !== 'admission' && !(ty === 'education' && /admission|counsell?ing/i.test(it.t))) return false;
    }else if(ty !== type) return false;
    if(p.ql.length && datable && type === 'job'){
      if(!(it.ql || []).some(function(k){ return p.ql.indexOf(k) !== -1; })) return false;
    }
    if(qlWords && it._h.indexOf(qlWords) === -1) return false;
    if(p.st && it._st.indexOf(p.st[0]) === -1) return false;
    if(p.dp && it._dp.indexOf(p.dp[0]) === -1) return false;
    if(p.age && it.age && (p.age < it.age[0] || p.age > it.age[1])) return false;
    for(var i=0;i<kwRes.length;i++){ if(!kwRes[i].test(it._h)) return false; }
    if(datable && it.d && it.d < day){ expired++; return false; }
    return true;
  });
  hits.sort(function(a, b){
    var da = datable && a.d ? a.d : '', db = datable && b.d ? b.d : '';
    if(!!da !== !!db) return da ? -1 : 1;
    if(da && da !== db) return da < db ? -1 : 1;
    var pa = a.p || '', pb = b.p || '';
    if(pa !== pb) return pa < pb ? 1 : -1;
    return a._i - b._i;
  });
  return {items: hits, expired: expired};
}

function hubLinks(p, items){
  var out = [];
  var slug = (p.ty && p.ty !== 'job') ? p.tsection : (p.section || null);
  if(!slug && p.dp){
    slug = {police:'police-jobs', railway:'railway-jobs', bank:'bank-jobs', teaching:'teaching-jobs', defence:'army-jobs', medical:'healthcare-jobs'}[p.dp[0]];
  }
  if(!slug && !p.st) slug = p.tsection || 'latest-jobs';
  if(slug) out.push({title:'Poori list (section page)', url:'/section/' + slug + '/'});
  if(p.st){
    var url = '/state-jobs/' + p.st[0] + '/';
    if((items || []).some(function(i){ return i.u === url; })) out.push({title:p.st[1] + ' Government Jobs', url:url});
  }
  return out;
}

function fmtDate(d){ return d.split('-').reverse().join('-'); }
function link(title, url){ return '[' + String(title).replace(/[[\]]/g, '') + '](' + BASE + url + ')'; }

/* Markdown for one page of results, built only from index fields. */
function format(result, p, offset, items){
  var total = result.items.length;
  var what = [p.st && p.st[1], p.dp && p.dp[1], p.qlabel.join(' / '), (p.ty && p.ty !== 'job') ? p.tlabel : 'Jobs']
    .filter(Boolean).join(' ') + (p.kw.length ? ' (' + p.kw.join(' ') + ')' : '');
  var page = result.items.slice(offset, offset + PAGE_SIZE);
  var parts = [total
    ? '**' + what + '**: ' + total + ' mile. Dikha rahe ' + (offset + 1) + '-' + (offset + page.length) + '.'
    : '**' + what + '**: abhi site par koi current item nahi mila.'];
  page.forEach(function(it){
    var meta = [];
    if((p.ty || 'job') === 'job' || p.ty === 'admission') meta.push(it.d ? 'Last date: ' + fmtDate(it.d) : 'Last date: page par dekhein');
    if(it.o) meta.push(it.o);
    parts.push(link(it.t, it.u) + (meta.length ? '\n' + meta.join(' · ') : ''));
  });
  if(offset + page.length >= total){
    if(result.expired) parts.push(result.expired + ' item ki last date nikal chuki hai, wo list me nahi.');
    parts.push(hubLinks(p, items).map(function(h){ return link(h.title, h.url); }).join('\n\n'));
  }
  return parts.filter(Boolean).join('\n\n');
}

var api = {parse:parse, filter:filter, format:format, hubLinks:hubLinks, prepare:prepare, PAGE_SIZE:PAGE_SIZE,
  isMore: function(q){ return /^\s*(aur|or|more|next|show\s*more|load\s*more|और)(\s+(dikhao|dikhaye|batao|jobs?|दिखाओ))?[\s.!?]*$/i.test(q); }};
if(typeof module !== 'undefined' && module.exports) module.exports = api;
else root.TSJQuery = api;
})(typeof window !== 'undefined' ? window : this);
