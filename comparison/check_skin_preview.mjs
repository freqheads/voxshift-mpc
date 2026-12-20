/** VoxShift-specific assertions; browser transport/screenshots live in DSP Lab. */
export default async function checkVoxShift(page) {
  await page.check('Concept panel and controls load',async()=>{
    page.assert(await page.evaluate("document.querySelectorAll('.part').length===22"),'Expected all concept controls');
  });
  await page.check('Image and font assets load',async()=>page.assertAssetsLoaded());
  await page.check('Deep House physical values display',async()=>{
    page.assert(await page.evaluate(`document.querySelector('[aria-label="Pitch value"]').textContent==='-12.00 st'`),'Pitch display');
    page.assert(await page.evaluate(`document.querySelector('[aria-label="Output value"]').textContent==='-3.0 dB'`),'Output display');
  });
  await page.check('Preset arrows and wrap',async()=>{
    await page.click('[aria-label="next"]');
    page.assert(await page.evaluate("document.querySelector('[aria-label=Preset]').textContent==='High Double'"),'Next preset');
    await page.click('[aria-label="previous"]');
    page.assert(await page.evaluate("document.querySelector('[aria-label=Preset]').textContent==='Deep House'"),'Previous preset');
    await page.select('#presets','6');await page.click('[aria-label="next"]');
    page.assert(await page.evaluate("document.querySelector('[aria-label=Preset]').textContent==='Neutral'"),'Wrap from last preset');
  });
  await page.check('Link, Bypass and mode buttons',async()=>{
    await page.click('[aria-label="link"]');await page.click('[aria-label="bypass"]');await page.click('[aria-label="robot"]');
    page.assert(await page.evaluate('state.values[3]===1&&state.values[7]===1&&state.values[4]===2'),'Toggle/radio binding');
  });
  await page.check('Dragging the native-sized dial changes pitch',async()=>{
    await page.select('#presets','0');await page.drag('[aria-label="pitch"]',{dy:-45});
    page.assert(await page.evaluate('state.values[1]>4'),'Pitch did not move');
  });
  await page.check('Captured stereo meter motion',async()=>{
    await page.click('#motion');
    await page.waitFor('state.left>0||state.right>0');
    page.assert(await page.evaluate('state.holdL>=state.left&&state.holdR>=state.right'),'Peak hold follows level');
  });
  await page.click('#reset');await page.evaluate('window.scrollTo(0,0)');
}
