import {createClient} from '@workos-inc/authkit-js'
const root=document.getElementById('partners')
root.innerHTML=`<style>
#partners [hidden]{display:none!important}#partners{padding:20px;background:white;border:1px solid #dcded6;border-radius:16px;margin:0 0 20px}
#partners .line{flex-wrap:wrap}#partners input{min-width:170px}
#partners button:disabled{opacity:.45;cursor:not-allowed}#partners select{font:inherit;padding:10px;border:1px solid #ddd;border-radius:8px}#partners output{display:block;white-space:pre-line;margin-top:10px}
</style><div class=line><h2>Trial memory</h2><button class=push id=login hidden>Sign in with WorkOS</button></div>
<p id=connections>Checking connections…</p>
<div class=line><input maxlength=180 id=intent placeholder="What matters to you in a notes app?" aria-label="Goal"><button id=voice disabled>Record goal</button><button id=recall disabled>Find past picks</button></div>
<div class=line><select id=selection aria-label="Preferred app"></select><button class=black id=save disabled>Save preference</button></div>
<details><summary>Where does my data go?</summary><p>Recording starts only on click and stops after 15 seconds. Deepgram receives audio only when you choose Transcribe. Pinecone stores a goal embedding, your selected app, pass count, run ID and time. One preference per run. Saving again replaces it. No notes, screenshots or transcript are stored in Pinecone. Provider charges may apply.</p></details><output aria-live=polite></output>`
const el=s=>root.querySelector(s),say=x=>el('output').textContent=x
const btn=el('#login'),voice=el('#voice'),goal=el('#intent'),pick=el('#selection')
for(const a of apps)pick.add(new Option(a.name,a.id))
let auth,rec,clip
async function post(path,payload){
 const headers={'X-Drive':'1','Content-Type':payload.type||'application/json'}
 if(auth)headers['X-Session']=await auth.getAccessToken()
 const res=await fetch('/'+path,{method:'POST',headers,body:payload instanceof Blob?payload:JSON.stringify(payload)})
 const json=await res.json()
 if(!res.ok)throw Error(json.error||'Request failed')
 return json
}
function bind(button,fn){button.onclick=async()=>{button.disabled=true;try{await fn()}catch(e){say(e.message)}finally{button.disabled=false}}}
bind(el('#save'),async()=>say('Saved '+(await post('save',{app:pick.value,goal:goal.value})).saved+' for this trial.'))
bind(el('#recall'),async()=>{
 const data=await post('recall',{goal:goal.value})
 say(data.matches.map(x=>x.app+' · '+x.passed+'/5 · similarity '+x.score+' · '+x.run).join('\n')||'No saved choices yet.')
})
bind(voice,async()=>{
 if(clip){
   const data=await post('voice',clip)
   goal.value=data.text;clip=null;voice.textContent='Record goal';say('Review the transcript before searching or saving.');return
 }
 if(rec?.state==='recording'){rec.stop();return}
 const stream=await navigator.mediaDevices.getUserMedia({audio:true})
 try{
 const parts=[],r=new MediaRecorder(stream);rec=r
 r.ondataavailable=e=>parts.push(e.data)
 r.onstop=()=>{stream.getTracks().forEach(t=>t.stop());clip=new Blob(parts,{type:r.mimeType.split(';')[0]});voice.textContent='Transcribe';say('Audio ready. Transcribe sends it to Deepgram. Reload to discard.')}
 r.start();voice.textContent='Stop recording'
 setTimeout(()=>{if(r.state==='recording')r.stop()},15000)
 }catch(e){stream.getTracks().forEach(t=>t.stop());throw e}
})
async function init(){
 const s=await (await fetch('/status')).json()
 const state=b=>b?'connected':'setup needed'
 el('#connections').textContent='Pinecone '+state(s.pinecone)+' · Deepgram '+state(s.deepgram)+' · '+(s.client?'WorkOS enabled':'WorkOS setup needed · shared private Fly profile')
 if(s.client){
   // Staging has no same-site WorkOS custom domain for refresh cookies.
   auth=await createClient(s.client,{redirectUri:location.origin+'/',devMode:s.staging===true})
   btn.hidden=false
   if(!auth.getUser()){btn.onclick=()=>auth.signIn();return}
   btn.textContent='Sign out';btn.onclick=()=>auth.signOut({returnTo:location.origin+'/'})
 }
 voice.disabled=!s.deepgram||!window.MediaRecorder
 el('#save').disabled=el('#recall').disabled=!s.pinecone
}
init().catch(()=>say('Could not initialize partner tools. Your scorecard is still available.'))
