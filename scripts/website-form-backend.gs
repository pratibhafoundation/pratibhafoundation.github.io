/**
 * Website-native forms, no Google Form UI or public spreadsheet.
 * Run setupWebsiteForms once from the foundation's Google account.
 * Deploy as Web app, Execute as Me, access Anyone.
 * Do not add this to an old script that already defines doPost.
 */
const WEBSITE_FORMS = {
  "volunteer": {
    "tab": "Volunteer Applications",
    "title": "Apply to volunteer",
    "fields": [
      [
        "full_name",
        "Full name",
        "text",
        true,
        120
      ],
      [
        "address",
        "Address (optional)",
        "textarea",
        false,
        500
      ],
      [
        "phone",
        "Phone number",
        "tel",
        true,
        20
      ],
      [
        "qualification",
        "Qualification",
        "text",
        true,
        150
      ],
      [
        "organisation",
        "Current organisation (if applicable)",
        "text",
        false,
        150
      ],
      [
        "days",
        "Available days",
        "days",
        true,
        100
      ],
      [
        "skills",
        "Skills and interests",
        "textarea",
        true,
        1500
      ]
    ]
  },
  "internship-program": {
    "tab": "Internship Applications",
    "title": "Apply for an internship",
    "fields": [
      [
        "full_name",
        "Full name",
        "text",
        true,
        120
      ],
      [
        "address",
        "Address (optional)",
        "textarea",
        false,
        500
      ],
      [
        "phone",
        "Phone number",
        "tel",
        true,
        20
      ],
      [
        "qualification",
        "Qualification",
        "text",
        true,
        150
      ],
      [
        "university",
        "University / institution",
        "text",
        true,
        150
      ],
      [
        "duration",
        "Duration of internship",
        "text",
        true,
        100
      ],
      [
        "start_date",
        "Preferred starting date",
        "date",
        true,
        10
      ]
    ]
  },
  "contact": {
    "tab": "Contact Enquiries",
    "title": "Send an enquiry",
    "fields": [
      [
        "full_name",
        "Full name",
        "text",
        true,
        120
      ],
      [
        "email",
        "Email address",
        "email",
        true,
        254
      ],
      [
        "phone",
        "Phone number (optional)",
        "tel",
        false,
        20
      ],
      [
        "message",
        "Your enquiry",
        "textarea",
        true,
        2000
      ]
    ]
  },
  "partnerships": {
    "tab": "Partnership Enquiries",
    "title": "Discuss a partnership",
    "submit_label": "Submit partnership enquiry",
    "choices": {
      "partnership_type": [
        "Corporate CSR",
        "Programme sponsorship",
        "Employee volunteering",
        "Institutional collaboration",
        "In-kind support",
        "Other"
      ]
    },
    "fields": [
      [
        "organisation",
        "Organisation name",
        "text",
        true,
        150
      ],
      [
        "full_name",
        "Contact person",
        "text",
        true,
        120
      ],
      [
        "designation",
        "Designation (optional)",
        "text",
        false,
        120
      ],
      [
        "email",
        "Email address",
        "email",
        true,
        254
      ],
      [
        "phone",
        "Phone number",
        "tel",
        true,
        20
      ],
      [
        "partnership_type",
        "Interested in partnering through",
        "select",
        true,
        100
      ],
      [
        "message",
        "Tell us about your proposed partnership",
        "textarea",
        true,
        2000
      ]
    ]
  }
};
const WEBSITE_ORIGINS = ['https://pratibhafoundation.github.io','https://pratibhafoundation.org','https://www.pratibhafoundation.org'];
const DAYS = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
const FOUNDATION_EMAIL = 'foundation.pratibha@gmail.com';
const MASTER_KEY = 'website_response_manager_id';
const TAB_PREFIX = 'website_response_tab_';

function verifyExecutionAccount_() {
  if(Session.getEffectiveUser().getEmail().toLowerCase()!==FOUNDATION_EMAIL)
    throw new Error('Run this project as the confirmed foundation Google account.');
}
function verifyPrivateWorkbook_(id) {
  const file=DriveApp.getFileById(id),owner=file.getOwner();
  if(!owner||owner.getEmail().toLowerCase()!==FOUNDATION_EMAIL)
    throw new Error('Response workbook is not owned by the foundation account.');
  if(file.getSharingAccess()!==DriveApp.Access.PRIVATE)
    throw new Error('Response workbook must have restricted sharing.');
}
function headers_(spec) {
  return ['Received at (IST)','Submission reference',...spec.fields.map(f=>f[1]),'Consent','Email notification'];
}
function notifyFoundation_(data,workbook,tab) {
  // Send a minimal alert only; applicant data stays in the private spreadsheet.
  // Called only for newly stored submissions, never for a duplicate reference.
  try {
    if(MailApp.getRemainingDailyQuota()<1)return 'Not sent — quota';
    MailApp.sendEmail({
      to: FOUNDATION_EMAIL,
      subject: 'Pratibha Foundation — New '+data.spec.tab,
      body: 'A new website submission has been recorded.\n\nCategory: '+data.spec.tab+
        '\nReference: '+data.id+'\n\nReview the private response tab:\n'+workbook.getUrl()+'#gid='+tab.getSheetId(),
      name: 'Pratibha Foundation Website'
    });
    return 'Sent';
  }catch(error){return 'Not sent — error';}
}
function setupWebsiteForms() {
  // Setup is owner-only even when the project is deployed as a public web app.
  verifyExecutionAccount_();
  const active=Session.getActiveUser().getEmail().toLowerCase();
  if(active!==FOUNDATION_EMAIL) throw new Error('Run setup from the confirmed foundation account in the Apps Script editor.');
  const lock=LockService.getScriptLock();lock.waitLock(30000);
  try {
    const props=PropertiesService.getScriptProperties();
    const saved=props.getProperty(MASTER_KEY);
    if(!saved&&props.getProperty('response_manager_spreadsheet_id')) throw new Error('An earlier Google Forms response workbook already exists in this project. Review it before creating a new one; no existing data was modified.');
    const workbook=saved?SpreadsheetApp.openById(saved):SpreadsheetApp.create('Pratibha Foundation — Response Manager');
    verifyPrivateWorkbook_(workbook.getId());
    if(!saved)props.setProperty(MASTER_KEY,workbook.getId());
    workbook.setSpreadsheetTimeZone('Asia/Kolkata');
    for(const [kind,spec] of Object.entries(WEBSITE_FORMS)){
      const stored=props.getProperty(TAB_PREFIX+kind);
      let tab=stored?workbook.getSheets().find(s=>String(s.getSheetId())===stored):workbook.getSheetByName(spec.tab);
      if(stored&&!tab)throw new Error('Missing saved response tab: '+spec.tab);
      if(!tab)tab=workbook.insertSheet(spec.tab);
      if(tab.getFormUrl())throw new Error('Existing native Google Forms tab; do not write website data into it.');
      const expected=headers_(spec);
      if(tab.getLastRow()===0){
        tab.getRange(1,1,1,expected.length).setValues([expected]);
        tab.getRange(1,1,1,expected.length).setFontWeight('bold').setBackground('#132c40').setFontColor('#ffffff');
        tab.setFrozenRows(1);tab.setColumnWidth(1,170);tab.setColumnWidth(2,260);
      }else{
        const actual=tab.getRange(1,1,1,expected.length).getValues()[0];
        if(JSON.stringify(actual)!==JSON.stringify(expected)){
          // Upgrade the earlier native-form schema only when the new column is unused.
          if(tab.getLastColumn()===expected.length-1&&actual[expected.length-1]===''&&JSON.stringify(actual.slice(0,-1))===JSON.stringify(expected.slice(0,-1))){
            tab.getRange(1,expected.length).setValue('Email notification').setFontWeight('bold').setBackground('#132c40').setFontColor('#ffffff');
          }else throw new Error('Existing headers do not match '+spec.tab+'. No rows overwritten.');
        }
      }
      props.setProperty(TAB_PREFIX+kind,String(tab.getSheetId()));
    }
    const empty=workbook.getSheetByName('Sheet1');
    if(empty&&empty.getLastRow()===0&&workbook.getSheets().length>1)workbook.deleteSheet(empty);
    console.log('Verified spreadsheet owner and notification recipient: '+FOUNDATION_EMAIL);
    console.log('Private Response Manager: '+workbook.getUrl());
    console.log('Setup complete. Deploy as Web app, execute as Me, access Anyone. Copy only the public /exec URL to CMS.');
    // Do not return workbook identifiers or response data to a public client.
  } finally {lock.releaseLock();}
}
function validReference_(value){return /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value||'');}
function safeCell_(value){
  // Google Sheets interprets formula-leading strings. Keep user inputs literal.
  return /^[\s\u0000-\u001f]*[=+\-@]/.test(value)?"'"+value:value;
}
function validateWebsiteSubmission_(event){
  const p=event&&event.parameter||{}, all=event&&event.parameters||{};
  const kind=String(p.form_kind||'');
  if(!Object.prototype.hasOwnProperty.call(WEBSITE_FORMS,kind)||!WEBSITE_ORIGINS.includes(p.reply_origin)||!validReference_(p.request_id))throw new Error('invalid');
  if(!event.postData||event.postData.length>16000||p.company_website||p.consent!=='yes')throw new Error('invalid');
  const spec=WEBSITE_FORMS[kind], allowed=new Set(['form_kind','reply_origin','request_id','consent','company_website',...spec.fields.map(f=>f[0])]);
  if(Object.keys(all).some(k=>!allowed.has(k)))throw new Error('invalid');
  for(const [key,values] of Object.entries(all))if(key!=='days'&&values.length!==1)throw new Error('invalid');
  const values=spec.fields.map(([key,label,type,required,max])=>{
    if(type==='days'){
      const selected=all[key]||[];
      if(!selected.length||selected.length>7||new Set(selected).size!==selected.length||selected.some(x=>!DAYS.includes(x)))throw new Error('invalid');
      return DAYS.filter(x=>selected.includes(x)).join(', ');
    }
    const v=String(p[key]||'').trim();
    if((required&&!v)||v.length>max||/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(v))throw new Error('invalid');
    if(v&&type==='email'&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v))throw new Error('invalid');
    if(v&&type==='tel'&&(!/^[+0-9 ()-]{7,20}$/.test(v)||v.replace(/\D/g,'').length<7))throw new Error('invalid');
    if(v&&type==='select'&&!(spec.choices&&spec.choices[key]||[]).includes(v))throw new Error('invalid');
    if(v&&type==='date'){
      const d=new Date(v+'T00:00:00Z');
      if(!/^\d{4}-\d{2}-\d{2}$/.test(v)||!Number.isFinite(d.getTime())||d.toISOString().slice(0,10)!==v)throw new Error('invalid');
    }
    return safeCell_(v);
  });
  return {kind,spec,id:p.request_id,origin:p.reply_origin,values};
}
function saveWebsiteSubmission_(data){
  verifyExecutionAccount_();
  const lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))return 'busy';
  try{
    const props=PropertiesService.getScriptProperties(),masterId=props.getProperty(MASTER_KEY),tabId=props.getProperty(TAB_PREFIX+data.kind);
    if(!masterId||!tabId)return 'unavailable';
    verifyPrivateWorkbook_(masterId);
    const workbook=SpreadsheetApp.openById(masterId),tab=workbook.getSheets().find(s=>String(s.getSheetId())===tabId);
    if(!tab||tab.getFormUrl())return 'unavailable';
    const expected=headers_(data.spec);
    if(JSON.stringify(tab.getRange(1,1,1,expected.length).getValues()[0])!==JSON.stringify(expected))return 'unavailable';
    const rows=tab.getLastRow();
    if(rows>1&&tab.getRange(2,2,rows-1,1).createTextFinder(data.id).matchEntireCell(true).findNext())return 'accepted';
    // Global guardrail, not a CAPTCHA or per-user limit. No IP or personal-data logs.
    const cache=CacheService.getScriptCache(),minute=Utilities.formatDate(new Date(),'Asia/Kolkata','yyyyMMddHHmm'),key='website-rate-'+minute;
    const count=Number(cache.get(key)||0);
    if(count>=20)return 'busy';
    cache.put(key,String(count+1),120);
    tab.appendRow([new Date(),data.id,...data.values,'Yes','Pending']);
    SpreadsheetApp.flush();
    // A notification failure must not undo or misreport a saved submission.
    // The row is authoritative; no automatic repeat emails for retries.
    try{
      const savedRow=tab.getLastRow();
      const notification=notifyFoundation_(data,workbook,tab);
      tab.getRange(savedRow,expected.length).setValue(notification);
      SpreadsheetApp.flush();
    }catch(error){console.warn('Notification status update incomplete; inspect private response tab.');}
    return 'accepted';
  }finally{lock.releaseLock();}
}
function responseHtml_(origin,id,status){
  const payload=JSON.stringify({type:'pratibha-form-result',requestId:id,status}).replace(/</g,'\\u003c');
  // Only a fixed origin and UUID are reflected; no personal data, workbook URLs or errors.
  const target=JSON.stringify(origin);
  return HtmlService.createHtmlOutput('<!doctype html><html><body><p>Submission processed. Return to the foundation website.</p><script>window.top.postMessage('+payload+','+target+');</script></body></html>').setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}
function doPost(e){
  const p=e&&e.parameter||{};
  if(!WEBSITE_ORIGINS.includes(p.reply_origin)||!validReference_(p.request_id))return HtmlService.createHtmlOutput('Invalid submission.');
  let status='invalid';
  try{
    const data=validateWebsiteSubmission_(e);
    try{status=saveWebsiteSubmission_(data);}catch(error){status='unavailable';}
  }catch(error){status='invalid';}
  return responseHtml_(p.reply_origin,p.request_id,status);
}
function doGet(){return HtmlService.createHtmlOutput('Pratibha Foundation form endpoint. Submit from the foundation website.');}
