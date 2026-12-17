let currentConversationId = null;
const $ = (id) => document.getElementById(id);
const api = async (url, options={}) => {
  const response = await fetch(url, {headers:{"Content-Type":"application/json", ...(options.headers||{})}, ...options});
  const data = await response.json().catch(()=>({}));
  if (!response.ok) throw new Error(data.detail || "요청을 처리하지 못했어.");
  return data;
};

function showPage(name) {
  document.querySelectorAll(".page").forEach(p=>p.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.page===name));
  $(name+"Page").classList.add("active");
  $("pageTitle").textContent = ({chat:"AI 채팅",assignments:"과제 관리",memories:"AI 기억"})[name];
  if(name==="assignments") loadAssignments();
  if(name==="memories") loadMemories();
}
document.querySelectorAll(".nav-item").forEach(b=>b.addEventListener("click",()=>showPage(b.dataset.page)));

function addMessage(role, text) {
  $("welcome").style.display="none";
  const wrap=document.createElement("div"); wrap.className="message "+(role==="user"?"user":"assistant");
  const avatar=document.createElement("div"); avatar.className="avatar"; avatar.textContent=role==="user"?"나":"✦";
  const bubble=document.createElement("div"); bubble.className="bubble"; bubble.textContent=text;
  wrap.append(avatar,bubble); $("messages").append(wrap); $("messages").scrollTop=$("messages").scrollHeight;
  return bubble;
}
async function sendMessage(text) {
  if(!text.trim()) return;
  addMessage("user",text);
  $("messageInput").value="";
  $("sendBtn").disabled=true;
  const pending=addMessage("assistant","답변을 생각하고 있어...");
  try {
    const data=await api("/api/chat",{method:"POST",body:JSON.stringify({message:text,conversation_id:currentConversationId})});
    currentConversationId=data.conversation_id; pending.textContent=data.answer;
  } catch(e) { pending.textContent="오류: "+e.message; }
  finally {$("sendBtn").disabled=false;$("messageInput").focus();}
}
$("chatForm").addEventListener("submit",e=>{e.preventDefault();sendMessage($("messageInput").value);});
$("messageInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("chatForm").requestSubmit();}});
document.querySelectorAll(".suggestion").forEach(b=>b.addEventListener("click",()=>sendMessage(b.dataset.prompt)));
$("newChat").addEventListener("click",()=>{currentConversationId=null;$("messages").innerHTML="";$("welcome").style.display="block";showPage("chat");});

async function loadStatus(){
  try{const d=await api("/api/health");$("statusDot").className="dot "+(d.api_key_configured?"ok":"bad");$("statusText").textContent=d.api_key_configured?`Gemini 연결 준비됨 · ${d.model}`:"API 키 설정 필요";}
  catch{$("statusDot").className="dot bad";$("statusText").textContent="서버 연결 실패";}
}
$("refreshStatus").addEventListener("click",loadStatus);

async function loadAssignments(){
  const list=$("assignmentList"); list.innerHTML="";
  try{
    const rows=await api("/api/assignments");
    if(!rows.length){list.innerHTML='<div class="empty">아직 등록된 과제가 없어. 위에서 첫 과제를 추가해 봐!</div>';return;}
    rows.forEach(x=>{
      const row=document.createElement("div");row.className="assignment"+(x.completed?" done":"");
      const check=document.createElement("input");check.type="checkbox";check.className="check";check.checked=x.completed;
      check.addEventListener("change",async()=>{await api(`/api/assignments/${x.id}`,{method:"PATCH"});loadAssignments();});
      const info=document.createElement("div");info.className="assignment-info";
      const title=document.createElement("b");title.textContent=x.title;
      const sub=document.createElement("small");sub.textContent=x.subject+(x.due_date?" · 마감 "+x.due_date:"");
      info.append(title,sub);
      const del=document.createElement("button");del.className="delete-btn";del.textContent="삭제";
      del.addEventListener("click",async()=>{if(confirm("이 과제를 삭제할까?")){await api(`/api/assignments/${x.id}`,{method:"DELETE"});loadAssignments();}});
      row.append(check,info,del);list.append(row);
    });
  }catch(e){list.innerHTML='<div class="empty">'+e.message+'</div>';}
}
$("assignmentForm").addEventListener("submit",async e=>{
  e.preventDefault();
  try{await api("/api/assignments",{method:"POST",body:JSON.stringify({subject:$("subjectInput").value,title:$("titleInput").value,due_date:$("dueInput").value})});$("assignmentForm").reset();loadAssignments();}
  catch(err){alert(err.message);}
});

async function loadMemories(){
  const list=$("memoryList");list.innerHTML="";
  try{
    const rows=await api("/api/memories");
    if(!rows.length){list.innerHTML='<div class="empty">저장된 기억이 없어. AI가 알아두면 좋을 내용을 추가해 봐!</div>';return;}
    rows.forEach(x=>{
      const row=document.createElement("div");row.className="memory-item";
      const content=document.createElement("div");content.className="memory-text";content.textContent=x.content;
      const del=document.createElement("button");del.className="delete-btn";del.textContent="삭제";
      del.addEventListener("click",async()=>{await api(`/api/memories/${x.id}`,{method:"DELETE"});loadMemories();});
      row.append(content,del);list.append(row);
    });
  }catch(e){list.innerHTML='<div class="empty">'+e.message+'</div>';}
}
$("memoryForm").addEventListener("submit",async e=>{
  e.preventDefault();
  try{await api("/api/memories",{method:"POST",body:JSON.stringify({content:$("memoryInput").value})});$("memoryInput").value="";loadMemories();}
  catch(err){alert(err.message);}
});
loadStatus();
