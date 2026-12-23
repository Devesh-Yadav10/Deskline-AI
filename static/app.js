"use strict";
const $=id=>document.getElementById(id);
const form=$("question-form"), input=$("question"), messages=$("messages"), send=$("send"), mic=$("mic"), status=$("voice-status");
let pending=false, recognition=null;
function el(tag,cls,txt){const node=document.createElement(tag);if(cls)node.className=cls;if(txt!==undefined)node.textContent=txt;return node;}
function speak(text){
  if(!("speechSynthesis" in window)){status.textContent="Text-to-speech is unavailable in this browser.";return}
  window.speechSynthesis.cancel();
  const utterance=new SpeechSynthesisUtterance(text);utterance.lang="en-IN";utterance.rate=.96;window.speechSynthesis.speak(utterance);
}
function message(role, text, result, question){
  const box=el("div","message "+role);box.append(el("div","meta",role==="user"?"You":"Deskline · "+(result?.status||"response")),el("div","message-text",text));
  if(result?.sources?.length)box.append(el("div","answer-source",result.sources.map(s=>s.document+" § "+s.section+" ("+s.id+")").join(" · ")));
  if(role==="agent"){
    const actions=el("div","response-actions");
    const read=el("button","read","Listen");read.type="button";read.addEventListener("click",()=>speak(text));actions.append(read);
    if(result?.status==="confirmation_required"){
      const confirm=el("button","confirm","Confirm mock ticket");confirm.type="button";confirm.addEventListener("click",async()=>{if(pending)return;confirm.disabled=true;await submit(question,true);});actions.append(confirm)
    }
    box.append(actions);
  }
  messages.append(box);box.scrollIntoView({behavior:"smooth",block:"nearest"});return box;
}
function renderActivity(result){
  const trace=$("trace"), sources=$("sources");trace.replaceChildren();sources.replaceChildren();
  for(const step of result.trace||[]){const row=el("div","step");row.append(el("strong","","✓"),el("span","",step));trace.append(row)}
  trace.append(el("div","empty","Mode: "+result.mode));
  if(!result.sources?.length)sources.append(el("div","empty","No policy or data source used for this response."));
  else for(const s of result.sources){const row=el("div","source");row.append(el("b","",s.title),el("small","",s.document+" · "+s.section+" · "+s.id));sources.append(row)}
}
async function submit(question,confirm=false,voice=false){
  question=question.trim();if(!question||pending)return;pending=true;send.disabled=true;mic.disabled=true;input.disabled=true;
  $("starter").hidden=true;message("user",question+(confirm?" (confirmed)":""));
  const loading=el("div","message agent","Checking…");messages.append(loading);
  try{
    const response=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question,confirm_ticket:confirm})});
    if(!response.ok)throw Error("Request failed");
    const result=await response.json();loading.remove();message("agent",result.answer,result,question);renderActivity(result);
    if(voice&&$("speak-replies").checked)speak(result.answer);
  }catch(e){loading.remove();message("agent","Couldn't reach the helpdesk. Check the server and try again.",{status:"unavailable"});}
  finally{pending=false;send.disabled=false;mic.disabled=!recognition;input.disabled=false;input.focus()}
}
form.addEventListener("submit",event=>{event.preventDefault();const q=input.value;input.value="";submit(q)});
document.querySelectorAll("[data-question]").forEach(button=>button.addEventListener("click",()=>submit(button.dataset.question)));
const SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition;
if(SpeechRecognition){
  recognition=new SpeechRecognition();recognition.lang="en-IN";recognition.interimResults=false;recognition.continuous=false;
  mic.addEventListener("click",()=>{try{if(mic.classList.contains("recording"))recognition.stop();else recognition.start()}catch(e){status.textContent="Couldn't start speech recognition."}});
  recognition.onstart=()=>{mic.classList.add("recording");status.textContent="Listening… speak your question."};
  recognition.onend=()=>{mic.classList.remove("recording");if(status.textContent.startsWith("Listening"))status.textContent="Microphone stopped."};
  recognition.onerror=e=>{status.textContent="Voice recognition: "+e.error+". Type your question instead."};
  recognition.onresult=e=>{const q=e.results[0][0].transcript;status.textContent="Heard: "+q;input.value="";submit(q,false,true)};
}else{mic.disabled=true;status.textContent="Voice input requires a supported browser (try Chrome or Edge).";}
fetch("/health").then(r=>r.json()).then(data=>{$("identity").textContent="Employee "+data.identity;$("system-status").textContent=data.model_configured?"Gemini configured":"Local mode · ready";}).catch(()=>{$("system-status").textContent="Server unavailable"});
