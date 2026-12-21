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
    await page.click('[aria-label="link"]');await page.click('[aria-label="bypass"]');
    page.assert(await page.evaluate('state.values[3]===1&&state.values[7]===1'),'Toggle binding');
    for(const [index,name] of ['robot','quantize','transpose','robot'].entries()){
      const target=[2,1,0,2][index];await page.click(`[aria-label="${name}"]`);
      page.assert(await page.evaluate(`state.values[4]===${target}&&document.querySelectorAll('[aria-pressed="true"]').length===1&&document.querySelector('[aria-label="${name}"]').getAttribute('aria-pressed')==='true'`),'Exclusive mode selection');
    }
  });
  await page.check('One click opens the preset menu and every preset loads',async()=>{
    for(let i=0;i<7;i++){
      await page.click('[aria-label="Preset"]');
      page.assert(await page.evaluate("!document.querySelector('#preset-menu').hidden&&document.querySelector('[aria-label=Preset]').getAttribute('aria-expanded')==='true'"),'Preset menu did not open');
      await page.click(`#preset-menu button:nth-child(${i+1})`);
      page.assert(await page.evaluate(`state.preset===${i}&&JSON.stringify(state.values)===JSON.stringify(plugin.programs[${i}].values)&&document.querySelector('#preset-menu').hidden`),'Preset did not load its complete control state');
    }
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
  await page.check('Clip lamps align with zero and distinguish channels',async()=>{
    await page.evaluate('if(animation){clearInterval(animation);animation=null}state.left=1;state.right=.999;state.holdL=state.holdR=1;draw()');
    page.assert(await page.evaluate(`!document.querySelector('[data-meter-clip="meter-left"]').hidden&&document.querySelector('[data-meter-clip="meter-right"]').hidden`),'Left clip isolation');
    page.assert(await page.evaluate(`(()=>{const panelRect=panel.getBoundingClientRect(),clipRect=document.querySelector('[data-meter-clip="meter-left"]').getBoundingClientRect();return Math.abs(clipRect.bottom-(panelRect.top+layout.meter_scale.zero_y*panelRect.width/1280))<.25})()`),'Red zone must start at the marked zero line');
    page.assert(await page.evaluate(`Array.from(document.querySelectorAll('[data-meter-hold="meter-left"]')).every(image=>image.hidden)&&Array.from(document.querySelectorAll('[data-meter-hold="meter-right"]')).filter(image=>!image.hidden).length===1`),'Clipping must suppress only its own white peak marker');
    await page.evaluate('state.left=.999;state.right=1;draw()');
    page.assert(await page.evaluate(`document.querySelector('[data-meter-clip="meter-left"]').hidden&&!document.querySelector('[data-meter-clip="meter-right"]').hidden`),'Right clip isolation');
    page.assert(await page.evaluate(`Array.from(document.querySelectorAll('[data-meter-hold="meter-right"]')).every(image=>image.hidden)&&Array.from(document.querySelectorAll('[data-meter-hold="meter-left"]')).filter(image=>!image.hidden).length===1`),'Peak marker must return when clipping clears');
    await page.evaluate('state.left=state.right=state.holdL=state.holdR=0;draw()');
    page.assert(await page.evaluate(`Array.from(document.querySelectorAll('[data-meter-clip]')).every(image=>image.hidden)`),'Clip lamps clear');
  });
  await page.click('#reset');await page.evaluate('window.scrollTo(0,0)');
}
