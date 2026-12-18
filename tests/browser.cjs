const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
const page=await browser.newPage();
page.setDefaultTimeout(4000);
const url=process.env.URL||'http://127.0.0.1:8102';
const button=name=>page.getByRole('button',{name,exact:true}).first().click();
const fill=(name,value)=>page.locator('[name="'+name+'"]').first().fill(value);
const check=async()=>{for(const width of [1440,390]){await page.setViewportSize({width,height:900});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout overflow '+width)}};
await page.goto(url);await check();
await fill('email','admin@example.test');await fill('password','Demo-pass-42');await button('Sign in');
await page.waitForSelector('nav');await check();
await page.getByText('+ Add monitor').click();await check();
await fill('name','Smoke');await fill('url','http://fixture.test/ok');await button('Save monitor');
await page.getByText('Smoke',{exact:true}).waitFor();await check();
await button('Pause');await button('Resume');
await page.getByText('Edit',{exact:true}).first().click();await fill('name','Updated');await button('Save monitor');
await page.getByText('Updated',{exact:true}).waitFor();await button('Delete');await button('Delete monitor');
await page.waitForSelector('.bars');await check();
await button('Sign out');await page.waitForSelector('.auth');console.log('Browser workflows passed');
}finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
