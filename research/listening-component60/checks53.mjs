export default async function(page){
 const durations=[];
 await page.check('Two cases and two muted native players',async()=>{
  const state=await page.evaluate(`(()=>{for(const a of document.querySelectorAll('audio')){a.muted=true;a.defaultMuted=true;a.volume=0}const data=JSON.parse(document.querySelector('#session-data').textContent);return {cases:data.cases.length,players:[...document.querySelectorAll('audio')].map(a=>({controls:a.controls,muted:a.muted,volume:a.volume}))}})()`);
  page.assert(state.cases===2&&state.players.length===2&&state.players.every(p=>p.controls&&p.muted&&p.volume===0));
  page.assert(await page.evaluate(`document.body.textContent.includes('diagnostic comparison of two synthesized-voice components')&&document.body.textContent.includes('missing breaths or consonants are expected')&&document.body.textContent.includes('Focus on pulsing rather than loudness')`));
 });
 await page.click('h1');
 for(const id of ['C0001','C0002']){
  await page.select('#case',id);
  await page.check(id+' switch pauses both players',async()=>{page.assert(await page.evaluate(`[...document.querySelectorAll('audio')].every(a=>a.paused&&a.muted&&a.volume===0)`))});
  for(const role of ['A','B']){
   await page.check(id+'/'+role+' local WAV decode and positive duration',async()=>{
    const selector='#audio-'+role.toLowerCase();
    await page.evaluate(`(async()=>{const a=document.querySelector(${JSON.stringify(selector)});a.muted=true;a.defaultMuted=true;a.volume=0;if(!a.muted||a.volume!==0||!a.src.startsWith('file:'))throw Error('Local muted playback required');await a.play()})()`);
    await page.waitFor(`(()=>{const a=document.querySelector(${JSON.stringify(selector)});return a.readyState>=2&&Number.isFinite(a.duration)&&a.duration>0&&a.currentTime>0&&a.muted&&a.volume===0})()`,{timeoutMs:10000});
    const data=await page.evaluate(`(()=>{const a=document.querySelector(${JSON.stringify(selector)});return {duration_seconds:a.duration,ready_state:a.readyState,muted:a.muted,volume:a.volume,other_paused:[...document.querySelectorAll('audio')].filter(b=>b!==a).every(b=>b.paused)}})()`);
    page.assert(data.other_paused&&data.muted&&data.volume===0);
    page.assert([716160/44100,1327104/44100].some(d=>Math.abs(data.duration_seconds-d)<=1/44100));
    durations.push({case_id:id,role,...data});
   });
  }
 }
 await page.select('#case','C0001');
 await page.check('Final switch leaves both players paused and muted',async()=>{page.assert(await page.evaluate(`[...document.querySelectorAll('audio')].every(a=>a.paused&&a.muted&&a.volume===0)`))});
 page.assert(durations.length===4&&['C0001','C0002'].every(id=>{const x=durations.filter(d=>d.case_id===id);return x.length===2&&Math.abs(x[0].duration_seconds-x[1].duration_seconds)<=1/44100})&&new Set(durations.map(d=>Math.round(d.duration_seconds*44100))).size===2);
 console.log('LOCAL_AB_DECODE '+JSON.stringify(durations));
}