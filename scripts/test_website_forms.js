// Pure backend validation tests; Google account and APIs are not invoked.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const code=fs.readFileSync('scripts/website-form-backend.gs','utf8');
const schema=JSON.parse(fs.readFileSync('scripts/website-form-fields.json','utf8'));
const ctx=vm.createContext({Date,console});
vm.runInContext(code,ctx);
assert.deepEqual(JSON.parse(vm.runInContext('JSON.stringify(WEBSITE_FORMS)',ctx)),schema);
const id='12345678-1234-4123-8123-123456789abc';
function payload(fields){
 const p={form_kind:'contact',reply_origin:'https://pratibhafoundation.github.io',request_id:id,consent:'yes',company_website:'',full_name:'CI fixture',email:'test@example.org',message:'Test only',...fields};
 return {parameter:p,parameters:Object.fromEntries(Object.entries(p).map(([k,v])=>[k,Array.isArray(v)?v:[v]])),postData:{length:1000}};
}
const validate=e=>ctx.validateWebsiteSubmission_(e);
assert.equal(validate(payload({})).kind,'contact');
assert.throws(()=>validate(payload({form_kind:'__proto__'})));
assert.throws(()=>validate(payload({reply_origin:'https://untrusted.example'})));
assert.throws(()=>validate(payload({consent:''})));
assert.throws(()=>validate(payload({email:'invalid'})));
assert.throws(()=>validate(payload({company_website:'spam'})));
assert.throws(()=>validate(payload({message:'a'.repeat(2001)})));
assert.throws(()=>validate(payload({sheet_id:'unauthorized'})));
assert.equal(ctx.safeCell_('=SUM(1,2)'),"'=SUM(1,2)");
assert.equal(ctx.safeCell_('+919426233488'),"'+919426233488");
const volunteer=payload({form_kind:'volunteer',qualification:'Graduate',phone:'9426233488',skills:'Teaching',days:['Monday','Wednesday']});
delete volunteer.parameter.email;delete volunteer.parameters.email;delete volunteer.parameter.message;delete volunteer.parameters.message;
assert.equal(validate(volunteer).values[5],'Monday, Wednesday');
volunteer.parameters.days=['Not a day'];assert.throws(()=>validate(volunteer));
console.log('PASS: native form/backend schema parity, routing allow-list, validation, consent, spam trap and formula protection');

 // Account lock, private ownership, fixed notification recipient and persistence
 // tests use in-memory mocks; no real emails, Drive or Sheets calls.
 const account='foundation.pratibha@gmail.com';
 let effective=account, owner=account, sharing='PRIVATE', sent=[], quota=100, mailFailure=false;
 ctx.Session={getEffectiveUser:()=>({getEmail:()=>effective})};
 ctx.DriveApp={Access:{PRIVATE:'PRIVATE'},getFileById:()=>({getOwner:()=>({getEmail:()=>owner}),getSharingAccess:()=>sharing})};
 ctx.MailApp={getRemainingDailyQuota:()=>quota,sendEmail:m=>{if(mailFailure)throw Error('mail unavailable');sent.push(m);}};
 ctx.verifyExecutionAccount_();ctx.verifyPrivateWorkbook_('master');
 effective='personal@example.org';assert.throws(()=>ctx.verifyExecutionAccount_());effective=account;
 owner='personal@example.org';assert.throws(()=>ctx.verifyPrivateWorkbook_('master'));owner=account;
 sharing='ANYONE';assert.throws(()=>ctx.verifyPrivateWorkbook_('master'));sharing='PRIVATE';
 const data=validate(payload({message:'Private fixture message'}));
 let rows=[Array.from(ctx.headers_(data.spec))];
 const tab={getSheetId:()=>42,getFormUrl:()=>null,getLastRow:()=>rows.length,
 getRange:(r,c,n,w)=>({getValues:()=>[rows[r-1]],createTextFinder:value=>({matchEntireCell:()=>({findNext:()=>rows.slice(1).find(row=>row[1]===value)||null})}),setValue:v=>{rows[r-1][c-1]=v;}}),
 appendRow:row=>rows.push(Array.from(row))};
 const workbook={getSheets:()=>[tab],getUrl:()=>'https://docs.google.com/spreadsheets/d/master/edit'};
 ctx.LockService={getScriptLock:()=>({tryLock:()=>true,releaseLock:()=>{}})};
 ctx.PropertiesService={getScriptProperties:()=>({getProperty:k=>k==='website_response_manager_id'?'master':'42'})};
 ctx.SpreadsheetApp={openById:()=>workbook,flush:()=>{}};
 ctx.CacheService={getScriptCache:()=>({get:()=>0,put:()=>{}})};
 ctx.Utilities={formatDate:()=>'202612022200'};
 assert.equal(ctx.saveWebsiteSubmission_(data),'accepted');
 assert.equal(rows.length,2);assert.equal(rows[1].at(-1),'Sent');
 assert.equal(sent.length,1);assert.equal(sent[0].to,account);
 assert(!sent[0].body.includes('Private fixture message'));
 assert.equal(ctx.saveWebsiteSubmission_(data),'accepted');assert.equal(rows.length,2);assert.equal(sent.length,1);
 quota=0;assert.equal(ctx.saveWebsiteSubmission_({...data,id:'22345678-1234-4123-8123-123456789abc'}),'accepted');
 assert.equal(rows[2].at(-1),'Not sent — quota');assert.equal(sent.length,1);
 quota=100;mailFailure=true;assert.equal(ctx.saveWebsiteSubmission_({...data,id:'32345678-1234-4123-8123-123456789abc'}),'accepted');
 assert.equal(rows[3].at(-1),'Not sent — error');
 effective='personal@example.org';assert.throws(()=>ctx.saveWebsiteSubmission_({...data,id:'42345678-1234-4123-8123-123456789abc'}));effective=account;
 owner='personal@example.org';assert.throws(()=>ctx.saveWebsiteSubmission_({...data,id:'42345678-1234-4123-8123-123456789abc'}));owner=account;
 sharing='ANYONE';assert.throws(()=>ctx.saveWebsiteSubmission_({...data,id:'42345678-1234-4123-8123-123456789abc'}));assert.equal(rows.length,4);
 console.log('PASS: fixed foundation execution identity, restricted workbook ownership, save-before-notify, deduplication and mail failure isolation');

 // Partnership-specific validation and independent response-tab routing.
 const partnerFields={form_kind:'partnerships',organisation:'CI organisation',full_name:'CI contact',designation:'Coordinator',email:'partner@example.org',phone:'9426233488',partnership_type:'Corporate CSR',message:'CI collaboration'};
 const partner=validate(payload(partnerFields));
 assert.equal(partner.spec.tab,'Partnership Enquiries');
 assert.equal(partner.values[5],'Corporate CSR');
 assert.throws(()=>validate(payload({...partnerFields,partnership_type:'Unapproved option'})));
 assert.throws(()=>validate(payload({...partnerFields,partnership_type:''})));
 assert.throws(()=>validate(payload({...partnerFields,organisation:''})));
 assert.throws(()=>validate(payload({...partnerFields,phone:''})));
 assert.equal(validate(payload({...partnerFields,designation:''})).values[2],'');
 const partnerRows=[Array.from(ctx.headers_(partner.spec))];
 const partnerTab={getSheetId:()=>43,getFormUrl:()=>null,getLastRow:()=>partnerRows.length,
 getRange:(r,c,n,w)=>({getValues:()=>[partnerRows[r-1]],createTextFinder:value=>({matchEntireCell:()=>({findNext:()=>partnerRows.slice(1).find(row=>row[1]===value)||null})}),setValue:v=>{partnerRows[r-1][c-1]=v;}}),
 appendRow:row=>partnerRows.push(Array.from(row))};
 sharing='PRIVATE';mailFailure=false;
 workbook.getSheets=()=>[tab,partnerTab];
 ctx.PropertiesService={getScriptProperties:()=>({getProperty:k=>({'website_response_manager_id':'master','website_response_tab_contact':'42','website_response_tab_partnerships':'43'})[k]})};
 assert.equal(ctx.saveWebsiteSubmission_(partner),'accepted');
 assert.equal(rows.length,4);assert.equal(partnerRows.length,2);
 assert.equal(partnerRows[1][2],'CI organisation');assert.equal(partnerRows[1][7],'Corporate CSR');
 assert.equal(partnerRows[1].at(-1),'Sent');assert.equal(sent.at(-1).to,account);
 assert.equal(sent.at(-1).subject,'Pratibha Foundation — New Partnership Enquiries');
 assert(!sent.at(-1).body.includes('CI organisation'));
 assert.equal(ctx.saveWebsiteSubmission_(partner),'accepted');assert.equal(partnerRows.length,2);
 console.log('PASS: partnership dropdown allow-list, required fields, independent tab routing and foundation notification');
