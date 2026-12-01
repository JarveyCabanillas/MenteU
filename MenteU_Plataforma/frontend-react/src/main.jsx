import React,{useState,useEffect,useLayoutEffect,useRef} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
const BASE=(import.meta.env.VITE_API_URL||'').replace(/\/$/,'');
const money=n=>Number(n)===0?'Gratuito':`S/ ${Number(n).toFixed(2)}`;
const date=s=>s?new Intl.DateTimeFormat('es-PE',{timeZone:'America/Lima',weekday:'long',day:'numeric',month:'short',hour:'numeric',minute:'2-digit'}).format(new Date(s)):'';
const day=s=>s?.slice(0,10)||'';
const dayLabel=s=>new Intl.DateTimeFormat('es-PE',{timeZone:'America/Lima',weekday:'long',day:'numeric'}).format(new Date(s+'T12:00:00-05:00'));
const timeLabel=s=>new Intl.DateTimeFormat('es-PE',{timeZone:'America/Lima',hour:'numeric',minute:'2-digit'}).format(new Date(s));
const profilePhotos=new Set(['p1','p2','p3','p4']);
function Photo({p}){
  if(profilePhotos.has(p.id))return <img className="avatar" src={'/assets/'+p.id+'.png'} alt=""/>;
  const initials=p.nombre.trim().split(/\s+/).slice(0,2).map(word=>word[0]).join('').toUpperCase();
  return <span className="avatar avatar-initials" aria-hidden="true">{initials}</span>;
}
const labels={bienestar_universitario:'Bienestar universitario',estres_academico:'Estrés académico',situaciones_personales:'Situaciones personales'};
const ratingFormat=new Intl.NumberFormat('es-PE',{minimumFractionDigits:1,maximumFractionDigits:1});
function ratingLabel(rating,count){
  if(!count)return 'Sin valoraciones';
  return `${ratingFormat.format(rating)} de 5 · ${count} ${count===1?'valoración':'valoraciones'}`;
}
const modalities={virtual:'Virtual',presencial:'Presencial',mixta:'Virtual / Presencial'};
const availableModalities=p=>p?.modalidad==='mixta'?['virtual','presencial']:[p?.modalidad||'virtual'];
const defaultProfessional={especialidad:'',modalidad:'virtual',costo:'',categoria:'situaciones_personales'};
const appointmentStatus={confirmada:'Confirmada',realizada:'Realizada'};
const paymentStatus={pendiente:'Pago al profesional pendiente',confirmado:'Pago confirmado por el profesional',simulado:'Pago en pruebas',no_aplica:'Sin pago'};
const phoneLink=phone=>'tel:'+phone.replace(/[^\d+]/g,'');
function AccountRole({value,onChange}){
  return <fieldset className="role-options">
    <legend>Tipo de cuenta</legend>
    {[['estudiante','Estudiante'],['profesional','Psicólogo/a']].map(([role,name])=><label key={role}>
      <input type="radio" name="rol" value={role} checked={value===role} onChange={()=>onChange(role)}/>
      <span>{name}</span>
    </label>)}
  </fieldset>;
}
function ProfessionalFields({value,onChange,institutional=false}){
  function update(event){
    onChange({...value,[event.target.name]:event.target.value});
  }
  return <>
    <label>Especialidad<input name="especialidad" value={value.especialidad} onChange={update} required minLength={2} maxLength={120}/></label>
    <label>Área de atención<select name="categoria" value={value.categoria} onChange={update}>
      {Object.entries(labels).map(([id,label])=><option key={id} value={id}>{label}</option>)}
    </select></label>
    <label>Modalidad<select name="modalidad" value={value.modalidad} onChange={update}>
      {Object.entries(modalities).map(([id,label])=><option key={id} value={id}>{label}</option>)}
    </select></label>
    {institutional?<p>Atención gratuita</p>:<label>Tarifa por sesión (S/)<input name="costo" type="number" min={20} max={45} step="0.01" value={value.costo} onChange={update} required/></label>}
  </>;
}
function AppointmentFacts({appointment,code=false}){
  const payment=paymentStatus[appointment.pago_estado]||(appointment.pago_demo?'Pago en pruebas':'');
  return <dl className="appointment-facts">
    {appointment.estudiante&&<><dt>Estudiante</dt><dd>{appointment.estudiante}</dd></>}
    <dt>Profesional</dt><dd>{appointment.nombre}</dd>
    <dt>Fecha y hora</dt><dd>{date(appointment.inicio)}</dd>
    <dt>Modalidad</dt><dd>{modalities[appointment.modalidad]||appointment.modalidad}</dd>
    <dt>Estado</dt><dd>{appointmentStatus[appointment.estado]||appointment.estado}</dd>
    <dt>Costo</dt><dd>{money(appointment.costo)}</dd>
    {payment&&<><dt>Pago</dt><dd>{payment}</dd></>}
    {code&&<><dt>Código</dt><dd>{appointment.id}</dd></>}
  </dl>;
}
function App(){
 const [path,Path]=useState(['welcome']);
 const screen=path.at(-1);
 const [auth,A]=useState(null),[health,H]=useState(null),[err,E]=useState(''),[busy,B]=useState(false),[alias,Alias]=useState(''),[email,Email]=useState(''),[pass,Pass]=useState(''),[registration,Reg]=useState(false),[sid,Sid]=useState(''),[messages,Msgs]=useState([]),[draft,Draft]=useState(''),[consent,Consent]=useState(false),[summary,Summary]=useState(''),[cat,Cat]=useState(''),[profiles,Profiles]=useState([]),[filter,Filter]=useState(''),[prof,Prof]=useState(null),[slots,Slots]=useState([]),[slot,Slot]=useState(null),[modal,Modal]=useState('virtual'),[accepted,Accepted]=useState(false),[receipt,Receipt]=useState(null),[queries,Queries]=useState([]),[query,Query]=useState(null),[proposal,Prop]=useState(null),[appointments,Appointments]=useState([]),[rating,Rating]=useState(0),[comment,Comment]=useState(''),[selectedDay,Day]=useState(''),[shownProposal,ShownProposal]=useState(null);
 const [authRole,setAuthRole]=useState('estudiante');
 const [professionalFields,setProfessionalFields]=useState(defaultProfessional);
 const [professionalProfile,setProfessionalProfile]=useState(null);
 const [agenda,setAgenda]=useState([]);
 const [agendaStart,setAgendaStart]=useState('');
 const [agendaEnd,setAgendaEnd]=useState('');
 const [appointmentId,setAppointmentId]=useState(null);
 const [shareContext,setShareContext]=useState(false);
 const [chatDraft,setChatDraft]=useState('');
 const [contact,setContact]=useState(null);
 const [contactForm,setContactForm]=useState({nombre:'',telefono:''});
 const [contactLoaded,setContactLoaded]=useState(false);
 const [sosOpen,setSosOpen]=useState(false);
 const [copyStatus,setCopyStatus]=useState('');
 const [modeFilter,ModeFilter]=useState('');
 const [profileReviews,ProfileReviews]=useState([]);
 const [notice,Notice]=useState('');
 const [draftOpen,DraftOpen]=useState(false);
 const [draftAuthorized,DraftAuthorized]=useState(false);
 const [resourceAuthorized,ResourceAuthorized]=useState(false);
 const [resources,Resources]=useState([]);
 async function api(path,body,token=auth?.token){let r=await fetch(BASE+'/api'+path,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});let d;try{d=await r.json()}catch{throw Error('El servidor no responde correctamente.')}if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'Revisa los datos ingresados.');return d;}
 async function run(fn){if(busy)return;B(true);E('');try{await fn()}catch(e){E(e.message||'No se pudo completar la operación.')}finally{B(false)}}
 const contentRef=useRef(null);
 const chatRef=useRef(null);
 const recentScroll=useRef(new Map());
 const nextScroll=useRef(0);
 const contactNumberRef=useRef(null);
 const contactRevision=useRef(0);
 const ownRole=auth?.usuario.rol;
 useLayoutEffect(()=>{
   if(contentRef.current)contentRef.current.scrollTop=nextScroll.current;
 },[screen]);
 useLayoutEffect(()=>{
   if(chatRef.current)chatRef.current.scrollTop=chatRef.current.scrollHeight;
 },[screen,messages,query?.mensajes.length]);
 function clearNavigationFeedback(){
   E('');
   Notice('');
   DraftOpen(false);
   DraftAuthorized(false);
   setSosOpen(false);
   setCopyStatus('');
 }
 function go(p,{root=false}={}){
   clearNavigationFeedback();
   if(contentRef.current)recentScroll.current.set(screen,contentRef.current.scrollTop);
   nextScroll.current=0;
   Path(current=>{
     if(root)return [p];
     if(current.at(-1)===p)return current;
     return [...current,p];
   });
 }
 function back(){
   clearNavigationFeedback();
   nextScroll.current=recentScroll.current.get(path.at(-2))||0;
   Path(current=>current.length>1?current.slice(0,-1):current);
 }
 function home(){
   go(ownRole==='profesional'?'dashboard':ownRole?'start':'welcome',{root:true});
 }
 function resetConversation(){
   Sid('');Msgs([]);setChatDraft('');Summary('');Cat('');Consent(false);
   ResourceAuthorized(false);Resources([]);setShareContext(false);
 }
 useEffect(()=>{api('/health').then(H).catch(()=>E('No se pudo conectar con MenteU. Intenta nuevamente.'))},[]);
 useEffect(()=>{
   if(ownRole!=='estudiante')return;
   let active=true;
   const revision=contactRevision.current;
   api('/perfil/contacto-emergencia').then(result=>{
     if(active&&revision===contactRevision.current){
       setContact(result.contacto);
       setContactLoaded(true);
     }
   }).catch(()=>{if(active&&revision===contactRevision.current)setContactLoaded(false)});
   return ()=>{active=false};
 },[auth]);
 function beginAuth(register){
   Reg(register);
   Pass('');
   go('login');
 }
 async function login(event){
   event.preventDefault();
   await run(async()=>{
     const credentials={correo:email.trim(),password:pass,rol:authRole};
     const body=registration?{...credentials,alias:alias.trim()}:credentials;
     if(registration&&authRole==='profesional')Object.assign(body,professionalFields,{costo:Number(professionalFields.costo)});
     const account=await api('/auth/'+(registration?'registro':'login'),body,null);
     A(account);
     Pass('');
     setProfessionalFields(defaultProfessional);
     go(account.usuario.rol==='profesional'?'dashboard':'start',{root:true});
   });
 }
 function logout(){
   A(null);Query(null);Prop(null);Prof(null);ProfileReviews([]);Slot(null);Receipt(null);Appointments([]);
   Draft('');Queries([]);Profiles([]);Slots([]);ShownProposal(null);setAppointmentId(null);
   Comment('');Rating(0);Alias('');Email('');Pass('');setAuthRole('estudiante');
   setContact(null);setContactLoaded(false);setContactForm({nombre:'',telefono:''});
   setProfessionalProfile(null);setProfessionalFields(defaultProfessional);setAgenda([]);
   setAgendaStart('');setAgendaEnd('');
   resetConversation();
   recentScroll.current.clear();
   go('welcome',{root:true});
 }
 async function send(text=chatDraft){
   if(!text.trim())return;
   await run(async()=>{
     if(health?.ai_mode==='gemini'&&!consent)throw Error('Autoriza el uso de Gemini antes de iniciar la conversación.');
     let id=sid;
     if(!id){id=(await api('/sesiones',{})).id;Sid(id)}
     const conversation=[...messages,{role:'user',text:text.trim()}].slice(-20);
     const response=await api('/chat',{session_id:id,messages:conversation,api_consent:consent});
     Msgs([...conversation,{role:'assistant',text:response.text}].slice(-20));
     setChatDraft('');
     go('chat');
   });
 }
 async function closeChat(){await run(async()=>{let r=await api('/resumen',{session_id:sid,messages,api_consent:consent});Summary(r.text);go('summary')})}
 const studentText=()=>messages.filter(m=>m.role==='user').map(m=>m.text).join(' ').slice(0,10000);
 async function directory(recommend=false){await run(async()=>{let c='';if(recommend){let r=await api('/recomendaciones',{session_id:sid,contexto:studentText(),autorizado:true});c=r.categoria}Cat(c);Profiles(await api('/profesionales'));Filter('');ModeFilter('');go('directory')})}
 async function openProfile(profile){
   await run(async()=>{
     const reviews=await api('/profesionales/'+profile.id+'/resenas');
     const rating=reviews.length?reviews.reduce((total,review)=>total+review.puntuacion,0)/reviews.length:null;
     Prof({...profile,rating,reviews:reviews.length});
     ProfileReviews(reviews);
     setShareContext(false);
     go('profile');
   });
 }
 async function requestResources(){
   await run(async()=>{
     const result=await api('/recursos',{session_id:sid,contexto:studentText(),autorizado:resourceAuthorized});
     Resources(result.recursos);
   });
 }
 function sharedContext(){
   return shareContext&&summary?{compartir_contexto:true,contexto:summary}:{};
 }
 async function chooseCalendar(){
   await run(async()=>{
     const available=await api('/disponibilidad?profesional_id='+prof.id);
     Slots(available);Day(day(available[0]?.inicio));Slot(null);Prop(null);
     Accepted(false);Modal(availableModalities(prof)[0]);
     go('calendar');
   });
 }
 async function startQuery(){
   await run(async()=>{
     const item=await api('/consultas/'+prof.id,sharedContext());
     Query(await api('/consultas/'+item.id));
     Draft('');
     go('human');
   });
 }
 async function openQuery(id){await run(async()=>{let q=await api('/consultas/'+id);Query(q);Draft('');if(auth.usuario.rol==='profesional')Slots(await api('/disponibilidad?profesional_id='+q.consulta.profesional_id));go('human')})}
 async function refreshQuery(){Query(await api('/consultas/'+query.consulta.id))}
 async function querySend(){if(!draft.trim())return;await run(async()=>{await api('/consultas/'+query.consulta.id+'/mensajes',{text:draft});Draft('');DraftOpen(false);DraftAuthorized(false);Notice('');await refreshQuery()})}
 async function generateDraft(){
   await run(async()=>{
     const result=await api('/consultas/'+query.consulta.id+'/borrador',{texto:draft,autorizado:draftAuthorized});
     Draft(result.texto);
     DraftOpen(false);
     DraftAuthorized(false);
     Notice('Borrador listo para editar.');
     document.getElementById('message')?.focus();
   });
 }
 async function propose(s){await run(async()=>{await api('/consultas/'+query.consulta.id+'/propuestas',{slot_id:s.id});await refreshQuery()})}
 async function acceptProposal(p){await run(async()=>{let ps=await api('/profesionales');let who=ps.find(x=>x.id===query.consulta.profesional_id);if(!who)throw Error('Perfil no disponible');Prof(who);Slot({id:p.disponibilidad_id,inicio:p.inicio});Prop(p.id);Accepted(false);Modal(availableModalities(who)[0]);go('confirm')})}
 async function reserve(){
   await run(async()=>{
     const result=await api('/citas',{
       slot_id:slot.id,
       modalidad:modal,
       condiciones:accepted,
       metodo_pago:Number(prof.costo)>0?'directo':undefined,
       proposal_id:proposal,
       ...(!proposal?sharedContext():{}),
     });
     Receipt({...result,nombre:prof.nombre});
     go('success',{root:true});
   });
 }
 async function myAppointments(){await run(async()=>{Appointments(await api('/citas'));go('appointments')})}
 async function myQueries(){await run(async()=>{Queries(await api('/consultas'));go('queries')})}
 async function openAppointment(id,refresh=false){
   await run(async()=>{
     const items=refresh?await api('/citas'):appointments;
     if(!items.some(item=>item.id===id))throw Error('No se encontró la cita.');
     if(refresh)Appointments(items);
     setAppointmentId(id);
     go('appointment');
   });
 }
 async function updateAppointment(action,message){
   await run(async()=>{
     await api('/citas/'+appointmentId+'/'+action,{});
     Appointments(await api('/citas'));
     Notice(message);
   });
 }
 async function saveReview(event){
   event.preventDefault();
   await run(async()=>{
     await api('/citas/'+appointmentId+'/resena',{puntuacion:rating,comentario:comment.trim()});
     Appointments(current=>current.map(appointment=>appointment.id===appointmentId?{...appointment,valorada:true}:appointment));
     Comment('');
     back();
     Notice('Valoración guardada.');
   });
 }
 function openAccount(){
   go('account');
   setContactForm(contact||{nombre:'',telefono:''});
   if(contactLoaded)return;
   run(async()=>{
     const result=await api('/perfil/contacto-emergencia');
     contactRevision.current++;
     setContact(result.contacto);
     setContactForm(result.contacto||{nombre:'',telefono:''});
     setContactLoaded(true);
   });
 }
 async function saveContact(event){
   event.preventDefault();
   await run(async()=>{
     const result=await api('/perfil/contacto-emergencia',{nombre:contactForm.nombre.trim(),telefono:contactForm.telefono.trim()});
     contactRevision.current++;
     setContact(result.contacto);
     setContactForm(result.contacto);
     setContactLoaded(true);
     Notice('Contacto de emergencia guardado.');
   });
 }
 async function removeContact(){
   await run(async()=>{
     await api('/perfil/contacto-emergencia/eliminar',{});
     contactRevision.current++;
     setContact(null);
     setContactForm({nombre:'',telefono:''});
     Notice('Contacto de emergencia eliminado.');
   });
 }
 async function copyContact(){
   try{
     await navigator.clipboard.writeText(contact.telefono);
     setCopyStatus('Número copiado.');
   }catch{
     contactNumberRef.current?.select();
     setCopyStatus('Número seleccionado. Cópialo con tu teclado.');
   }
 }
 async function openProfessionalProfile(){
   await run(async()=>{
     const profile=await api('/profesionales/mi-perfil');
     setProfessionalProfile(profile);
     setProfessionalFields({especialidad:profile.especialidad,categoria:profile.categoria,modalidad:profile.modalidad,costo:profile.costo});
     go('professional-profile');
   });
 }
 async function saveProfessionalProfile(event){
   event.preventDefault();
   await run(async()=>{
     const result=await api('/profesionales/mi-perfil',{...professionalFields,costo:Number(professionalFields.costo)});
     setProfessionalProfile(result);
     Notice('Perfil actualizado.');
   });
 }
 async function openAgenda(){
   await run(async()=>{
     setAgenda(await api('/profesionales/mi-agenda'));
     go('agenda');
   });
 }
 async function saveSlot(event){
   event.preventDefault();
   await run(async()=>{
     await api('/profesionales/mi-agenda',{inicio:agendaStart,fin:agendaEnd});
     setAgenda(await api('/profesionales/mi-agenda'));
     setAgendaStart('');setAgendaEnd('');
     Notice('Horario agregado.');
   });
 }
 async function removeSlot(id){
   await run(async()=>{
     await api('/profesionales/mi-agenda/'+id+'/eliminar',{});
     setAgenda(await api('/profesionales/mi-agenda'));
     Notice('Horario eliminado.');
   });
 }
 const title={welcome:'Tu espacio para hablar',login:registration?'Crear cuenta':'Iniciar sesión',start:'Hola, ¿cómo estás hoy?',chat:'Conversación con IA',summary:'Gracias por compartir conmigo',resources:'Recursos de bienestar',directory:'Opciones que podrían ayudarte',profile:prof?.nombre||'Perfil de atención','share-context':'¿Quieres compartir tu resumen?',coordinate:'¿Cómo prefieres coordinar?',calendar:'Selecciona fecha y hora',human:'Chat con profesional',proposal:'Propuesta de horario',confirm:'Confirma tu cita',success:'Cita confirmada',appointments:'Mis citas',appointment:'Detalle de la cita',queries:'Mis consultas',dashboard:'Panel profesional',review:'¿Cómo fue tu experiencia?',account:'Mi cuenta','professional-profile':'Mi perfil profesional',agenda:'Mi disponibilidad'};
 const logged=!!auth,pro=ownRole==='profesional';
 const currentAppointment=appointments.find(item=>item.id===appointmentId);
 const composer=fn=>{
   const human=screen==='human';
   const value=human?draft:chatDraft;
   const messageField={
     id:'message',
     value,
     onChange:event=>(human?Draft:setChatDraft)(event.target.value),
     readOnly:busy,
     placeholder:'Escribe un mensaje…',
   };
   return <form className="composer" onSubmit={event=>{event.preventDefault();fn()}}>
     <label className="sr" htmlFor="message">Mensaje</label>
     {human?<textarea {...messageField} rows={2} maxLength={1000}/>:<input {...messageField} maxLength={2000}/>}
     <button disabled={busy||!value.trim()} type="submit">Enviar</button>
   </form>;
 };
 const visibleProfiles=profiles.filter(profile=>{
   if(filter==='free')return Number(profile.costo)===0;
   if(filter==='mode'&&modeFilter)return availableModalities(profile).includes(modeFilter);
   return true;
 }).sort((a,b)=>{
   if(filter==='price')return Number(a.costo)-Number(b.costo);
   if(filter==='rating')return Number(b.rating||0)-Number(a.rating||0);
   return Number(b.categoria===cat)-Number(a.categoria===cat);
 });
 return <div className="layout"><main className={'phone screen-'+screen}>
 <header>
   <button className="back" aria-label="Volver" onClick={back} disabled={path.length<2||busy}>‹</button>
   <img className="header-logo" src="/assets/logo.png" alt="MenteU"/>
   <button className="secondary home" disabled={busy} onClick={home}>Inicio</button>
 </header>
 {!pro&&['chat','summary'].includes(screen)&&<aside className="sos-bar" aria-label="Contacto de emergencia">
   <div className="sos-actions">
     {contact?<a className="sos-button" href={phoneLink(contact.telefono)} aria-label={'SOS: llamar a '+contact.nombre}>SOS</a>:
       <button className="sos-button" type="button" aria-expanded={sosOpen} onClick={()=>setSosOpen(!sosOpen)}>SOS</button>}
     {contact&&<button className="ghost" aria-expanded={sosOpen} onClick={()=>setSosOpen(!sosOpen)}>{sosOpen?'Ocultar número':'Ver número'}</button>}
   </div>
   {sosOpen&&<div className="sos-details">
     {contact?<>
       <label>{contact.nombre}<input ref={contactNumberRef} readOnly value={contact.telefono}/></label>
       <button className="ghost" onClick={copyContact}>Copiar número</button>
       {copyStatus&&<span role="status">{copyStatus}</span>}
     </>:<>
       <p>{contactLoaded?'Agrega un contacto de confianza para poder llamarlo desde SOS.':'Consulta tu contacto de emergencia en Mi cuenta.'}</p>
       <button className="ghost" disabled={busy} onClick={openAccount}>Configurar contacto</button>
     </>}
   </div>}
 </aside>}
 <section ref={contentRef} className="content" aria-busy={busy}>
 {screen!=='welcome'&&<h1>{title[screen]}</h1>}
 {err&&<div role="alert" className="error">{err}</div>}
 {notice&&<p role="status" className="notice">{notice}</p>}
 {busy&&<p role="status" className="processing">Procesando…</p>}
 {screen==='welcome'&&<>
   <div className="hero"><img src="/assets/logo.png" alt="MenteU"/></div>
   <p className="welcome-copy">Tu espacio para hablar<br/>cuando lo necesites.</p>
   <div className="welcome-space"/>
   <button onClick={()=>beginAuth(false)}>Iniciar sesión</button>
   <button className="secondary" onClick={()=>beginAuth(true)}>Registrarme</button>
 </>}
 {screen==='login'&&<form className="auth-form" onSubmit={login}>
   <AccountRole value={authRole} onChange={setAuthRole}/>
   {registration&&<label>{authRole==='profesional'?'Nombre profesional':'Nombre o alias'}<input required value={alias} onChange={event=>Alias(event.target.value)} minLength={2} maxLength={80} autoComplete={authRole==='profesional'?'name':'nickname'}/></label>}
   <label>Correo electrónico<input type="email" required value={email} onChange={event=>Email(event.target.value)} autoComplete="username"/></label>
   <label>Contraseña<input type="password" required minLength={registration?10:1} value={pass} onChange={event=>Pass(event.target.value)} autoComplete={registration?'new-password':'current-password'}/></label>
   {registration&&<p className="muted">Usa al menos 10 caracteres para la contraseña.</p>}
   {registration&&authRole==='profesional'&&<>
     <ProfessionalFields value={professionalFields} onChange={setProfessionalFields}/>
     <p className="muted">Tu perfil aparecerá en el directorio después de su aprobación.</p>
   </>}
   <button disabled={busy}>{registration?'Crear cuenta':'Iniciar sesión'}</button>
 </form>}
 {screen==='start'&&<>
   {messages.length>0?<>
     <button className="secondary" onClick={()=>go(summary?'summary':'chat')}>{summary?'Ver resumen':'Continuar conversación'}</button>
     <button className="ghost" onClick={resetConversation}>Nueva conversación</button>
   </>:<>
     <p>Puedes comenzar por aquí:</p>
     {health?.ai_mode==='gemini'&&<label className="check"><input type="checkbox" checked={consent} onChange={event=>Consent(event.target.checked)}/>Autorizo compartir mis mensajes con Gemini para esta conversación.</label>}
     {['Quiero contar cómo me siento','Tuve un día difícil','Me preocupa algo','Solo quiero conversar'].map(text=><button className="secondary" key={text} disabled={busy} onClick={()=>send(text)}>{text}</button>)}
     <p className="write-hint">También puedes escribir lo que quieras.</p>
     {composer(()=>send())}
   </>}
   <button className="ghost" disabled={busy} onClick={()=>directory()}>Ver opciones de apoyo</button>
   <button className="ghost" disabled={busy} onClick={myAppointments}>Mis citas</button>
   <button className="ghost" disabled={busy} onClick={myQueries}>Mis consultas</button>
   <button className="ghost" disabled={busy} onClick={openAccount}>Mi cuenta</button>
 </>}
 {screen==='account'&&!pro&&<form onSubmit={saveContact}>
   <h2>Contacto de emergencia</h2>
   <p>Agrega a alguien de confianza para llamarlo desde SOS. El contacto es opcional y puedes cambiarlo cuando quieras.</p>
   <label>Nombre del contacto<input required maxLength={80} autoComplete="off" value={contactForm.nombre} onChange={event=>setContactForm({...contactForm,nombre:event.target.value})}/></label>
   <label>Número de teléfono<input type="tel" required maxLength={24} autoComplete="off" value={contactForm.telefono} onChange={event=>setContactForm({...contactForm,telefono:event.target.value})}/></label>
   <button disabled={busy}>Guardar contacto</button>
   {contact&&<button className="ghost" type="button" disabled={busy} onClick={removeContact}>Eliminar contacto</button>}
 </form>}
 {screen==='chat'&&<>
   <p className="muted">Orientación de bienestar sin diagnóstico clínico.</p>
   <div ref={chatRef} className="chat" aria-live="polite">{messages.map((message,index)=><div key={index} className={'bubble '+message.role}><small>{message.role==='user'?'Tú':'MenteU'}</small>{message.text}</div>)}</div>
   {summary?<button onClick={()=>go('summary')}>Volver al resumen</button>:<>
     {composer(()=>send())}
     <button disabled={busy} onClick={closeChat}>Cerrar conversación</button>
   </>}
 </>}
 {screen==='summary'&&<>
   <p>De nuestra conversación:</p>
   <div className="panel">{summary}</div>
   <p>MenteU puede usar tus mensajes para sugerirte un área de atención si lo autorizas.</p>
   <button disabled={busy} onClick={()=>directory(true)}>Ver opciones de apoyo</button>
   <button className="secondary" onClick={()=>directory()}>Ver todas sin analizar mi texto</button>
   <button className="secondary" onClick={()=>go('resources')}>Ver recursos de bienestar</button>
   <button className="ghost" onClick={()=>{resetConversation();home()}}>Terminar conversación</button>
 </>}
 {screen==='resources'&&<>
   <label className="check">
     <input type="checkbox" checked={resourceAuthorized} disabled={busy} onChange={event=>{
       ResourceAuthorized(event.target.checked);
       if(!event.target.checked)Resources([]);
     }}/>
     Autorizo usar mis mensajes para sugerir recursos
   </label>
   <button disabled={busy||!resourceAuthorized} onClick={requestResources}>Sugerir recursos</button>
   <div aria-live="polite">
     {resources.map(resource=><article key={resource.titulo} className="panel light">
       <h2>{resource.titulo}</h2>
       <p>{resource.descripcion}</p>
     </article>)}
   </div>
   <button className="ghost" onClick={back}>Volver al resumen</button>
 </>}
 {screen==='directory'&&<>
   <p>Compara las opciones de atención y elige la que prefieras.</p>
   {cat&&<p className="muted">Sugerencia orientativa: {labels[cat]||cat}</p>}
   <div className="filters">
     {[['free','Gratis'],['price','Precio'],['mode','Modalidad'],['rating','Calificación'],['','Todos']].map(([key,text])=><button key={text} aria-pressed={filter===key} className={filter===key?'':'secondary'} onClick={()=>Filter(key)}>{text}</button>)}
   </div>
   {filter==='mode'&&<label>Modalidad de atención
     <select value={modeFilter} onChange={event=>ModeFilter(event.target.value)}>
       <option value="">Todas las modalidades</option>
       <option value="virtual">Virtual</option>
       <option value="presencial">Presencial</option>
     </select>
   </label>}
   {visibleProfiles.length===0&&<p>Sin perfiles para esta selección.</p>}
   {visibleProfiles.map(profile=><article className="profile" key={profile.id}>
     <Photo p={profile}/>
     <div>
       <h2>{profile.nombre}</h2>
       <p>{profile.especialidad}<br/>{money(profile.costo)}{Number(profile.costo)>0?' por sesión':''}<br/>{modalities[profile.modalidad]}</p>
       <small>{ratingLabel(profile.rating,profile.reviews)}</small>
     </div>
     <button className="secondary compact" disabled={busy} onClick={()=>openProfile(profile)}>Ver perfil</button>
   </article>)}
   <button className="ghost" onClick={back}>Volver</button>
 </>}
 {screen==='profile'&&prof&&<>
   <div className="profile feature">
     <Photo p={prof}/>
     <div>
       {Number(prof.costo)===0&&<p>Servicio gratuito de psicología universitaria</p>}
       <p>{ratingLabel(prof.rating,prof.reviews)}</p>
     </div>
   </div>
   <p>Especialidades: {prof.especialidad}<br/>Modalidad: {modalities[prof.modalidad]}<br/>{money(prof.costo)}{Number(prof.costo)>0?' por sesión':''}</p>
   <section className="panel light" aria-labelledby="reviews-title">
     <h2 id="reviews-title">Reseñas de estudiantes</h2>
     {profileReviews.length===0?<p>Aún no hay valoraciones.</p>:profileReviews.map((review,index)=><article key={index} className="review-entry">
       <strong>{review.puntuacion} de 5</strong>
       {review.comentario&&<p>{review.comentario}</p>}
     </article>)}
   </section>
   <button disabled={busy} onClick={()=>go('share-context')}>Continuar</button>
 </>}
 {screen==='share-context'&&prof&&<>
   {summary?<div className="panel">
     <p>Puedes enviar este resumen a {prof.nombre} al reservar una cita o abrir el chat.</p>
     <details>
       <summary>Leer mi resumen</summary>
       <p>{summary}</p>
     </details>
   </div>:<p>Puedes coordinar con {prof.nombre} en cualquier momento. Si cierras una conversación con IA, tendrás la opción de compartir su resumen.</p>}
   {summary&&<button disabled={busy} onClick={()=>{setShareContext(true);go('coordinate')}}>Compartir resumen</button>}
   <button className={summary?'secondary':''} disabled={busy} onClick={()=>{setShareContext(false);go('coordinate')}}>Continuar sin compartir</button>
 </>}
 {screen==='coordinate'&&prof&&<>
   <div className="panel"><h2>{prof.nombre}</h2><p>Elige un horario disponible o escríbele para coordinar la atención.</p></div>
   {shareContext&&summary&&<p className="muted">Has elegido compartir el resumen con este profesional.</p>}
   <button disabled={busy} onClick={chooseCalendar}>Seleccionar fecha y hora</button>
   <button className="secondary" disabled={busy} onClick={startQuery}>Chat con profesional</button>
 </>}
 {screen==='calendar'&&<>
   <p>{prof?.nombre}</p>
   {slots.length>0?<>
     <h2>Fechas disponibles</h2>
     <div className="days">{[...new Set(slots.map(item=>day(item.inicio)))].map(value=><button key={value} className={selectedDay===value?'':'secondary'} aria-pressed={selectedDay===value} onClick={()=>{
       if(selectedDay!==value){Day(value);Slot(null);Accepted(false)}
     }}>{dayLabel(value)}</button>)}</div>
     <h2>Horarios disponibles</h2>
     <div className="slots">{slots.filter(item=>day(item.inicio)===selectedDay).map(item=><button key={item.id} className={slot?.id===item.id?'':'secondary'} aria-pressed={slot?.id===item.id} onClick={()=>{
       if(slot?.id!==item.id){Slot(item);Accepted(false)}
     }}>{timeLabel(item.inicio)}</button>)}</div>
   </>:<p>Este profesional no tiene horarios disponibles.</p>}
   <div className="panel">{slot?date(slot.inicio):'Elige una fecha y hora.'}</div>
   <button disabled={!slot||busy} onClick={()=>go('confirm')}>Continuar con este horario</button>
 </>}
 {screen==='dashboard'&&<>
   <button disabled={busy} onClick={myQueries}>Consultas recibidas</button>
   <button className="secondary" disabled={busy} onClick={myAppointments}>Citas asignadas</button>
   <button className="secondary" disabled={busy} onClick={openAgenda}>Mi disponibilidad</button>
   <button className="ghost" disabled={busy} onClick={openProfessionalProfile}>Mi perfil profesional</button>
 </>}
 {screen==='professional-profile'&&professionalProfile&&<form onSubmit={saveProfessionalProfile}>
   <p>{professionalProfile.nombre}</p>
   <p className="panel">{professionalProfile.estado==='aprobado'?'Perfil aprobado':'Pendiente de aprobación'}</p>
   <ProfessionalFields value={professionalFields} onChange={setProfessionalFields} institutional={professionalProfile.tipo==='institucional'}/>
   <button disabled={busy}>Guardar perfil</button>
 </form>}
 {screen==='agenda'&&<>
   <form onSubmit={saveSlot}>
     <h2>Agregar disponibilidad</h2>
     <p className="muted">El horario corresponde a Lima.</p>
     <label>Inicio<input type="datetime-local" value={agendaStart} onChange={event=>setAgendaStart(event.target.value)} required/></label>
     <label>Fin<input type="datetime-local" min={agendaStart} value={agendaEnd} onChange={event=>setAgendaEnd(event.target.value)} required/></label>
     <button disabled={busy}>Agregar horario</button>
   </form>
   <h2>Horarios registrados</h2>
   {agenda.length===0&&<p>Aún no tienes horarios.</p>}
   {agenda.map(item=><article className="panel light agenda-slot" key={item.id}>
     <div><strong>{date(item.inicio)}</strong><p>Hasta las {timeLabel(item.fin)} · {item.estado==='libre'?'Libre':'Reservado'}</p></div>
     {item.estado==='libre'&&<button className="ghost" disabled={busy} onClick={()=>removeSlot(item.id)}>Quitar</button>}
   </article>)}
 </>}
 {screen==='queries'&&<>
   {queries.length===0&&<p>Aún no hay consultas.</p>}
   {queries.map(item=><button key={item.id} className="secondary" disabled={busy} onClick={()=>openQuery(item.id)}>{pro?item.alias:item.nombre}</button>)}
 </>}
 {screen==='human'&&query&&<>
   {query.consulta.contexto_autorizado&&<details className="panel light"><summary>Resumen compartido por el estudiante</summary><p>{query.consulta.contexto_autorizado}</p></details>}
   <div className="chat" ref={chatRef} aria-live="polite">
     {query.mensajes.length===0&&<p className="muted">Aún no hay mensajes.</p>}
     {query.mensajes.map(message=><div key={message.id} className={'bubble '+(message.emisor_id===auth.usuario.id?'user':'assistant')}>{message.contenido}</div>)}
   </div>
   {composer(querySend)}
   {!pro&&(draftOpen?<div className="panel light">
     <label className="check">
       <input type="checkbox" checked={draftAuthorized} disabled={busy} onChange={event=>DraftAuthorized(event.target.checked)}/>
       Autorizo usar este texto para preparar un borrador
     </label>
     <button disabled={busy||!draftAuthorized||!draft.trim()} onClick={generateDraft}>Generar borrador</button>
     <button className="ghost" disabled={busy} onClick={()=>{DraftOpen(false);DraftAuthorized(false)}}>Cancelar borrador</button>
   </div>:<button className="secondary" disabled={busy||!draft.trim()} onClick={()=>{DraftOpen(true);Notice('')}}>Preparar borrador</button>)}
   <button className="ghost" disabled={busy} onClick={()=>run(refreshQuery)}>Actualizar mensajes</button>
   {pro?<><h2>Proponer horario</h2>{slots.length===0&&<p>No hay horarios libres en tu disponibilidad.</p>}{slots.map(item=><button key={item.id} className="secondary" disabled={busy} onClick={()=>propose(item)}>{date(item.inicio)}</button>)}</>:
     <button disabled={busy} onClick={()=>run(async()=>{
       const refreshed=await api('/consultas/'+query.consulta.id);
       Query(refreshed);
       const pending=refreshed.propuestas.find(item=>item.estado==='pendiente');
       if(!pending)throw Error('Aún no hay una propuesta de horario pendiente.');
       ShownProposal(pending);
       go('proposal');
     })}>Ver propuesta de horario</button>}
   {query.propuestas.length>0&&<h2>Historial de propuestas</h2>}
   {query.propuestas.map(item=><div className="panel" key={item.id}>{date(item.inicio)} · {item.estado}</div>)}
 </>}
 {screen==='proposal'&&shownProposal&&<>
   <div className="panel proposal-card"><h2>Horario propuesto</h2><p>{date(shownProposal.inicio)}</p></div>
   <button disabled={busy} onClick={()=>acceptProposal(shownProposal)}>Aceptar</button>
   <button className="secondary" disabled={busy} onClick={()=>run(async()=>{
     await api('/propuestas/'+shownProposal.id+'/rechazar',{});
     await refreshQuery();
     back();
     Notice('Propuesta rechazada.');
   })}>Rechazar</button>
 </>}
 {screen==='confirm'&&prof&&slot&&<>
   <div className="panel">
     <h2>Resumen de la cita</h2>
     <dl className="appointment-facts">
       <dt>Profesional</dt><dd>{prof.nombre}</dd>
       <dt>Fecha y hora</dt><dd>{date(slot.inicio)}</dd>
       <dt>Costo</dt><dd>{money(prof.costo)}</dd>
     </dl>
   </div>
   <label>Modalidad<select value={modal} onChange={event=>Modal(event.target.value)}>{availableModalities(prof).map(mode=><option key={mode} value={mode}>{modalities[mode]}</option>)}</select></label>
   {Number(prof.costo)>0&&<>
     <label>Forma de pago<select defaultValue="directo"><option value="directo">Pagar al profesional</option></select></label>
     <p className="muted">Coordina el pago directamente con el profesional. La cita quedará confirmada y el pago figurará como pendiente hasta que el profesional lo registre.</p>
   </>}
   {shareContext&&summary&&!proposal&&<p className="muted">Al confirmar, compartirás tu resumen con {prof.nombre}.</p>}
   <details className="reservation-terms">
     <summary>Condiciones de la reserva</summary>
     <p>La cita se reserva en el horario elegido, en modalidad {modalities[modal].toLowerCase()} y por {Number(prof.costo)>0?money(prof.costo):'atención gratuita'}. {Number(prof.costo)>0?'El pago se coordina directamente con el profesional.':''}</p>
   </details>
   <label className="check"><input type="checkbox" checked={accepted} onChange={event=>Accepted(event.target.checked)}/>Acepto las condiciones de la reserva</label>
   <button disabled={busy||!accepted} onClick={reserve}>Confirmar cita</button>
   <button className="ghost" disabled={busy} onClick={back}>Volver</button>
 </>}
 {screen==='success'&&receipt&&<>
   <div className="success"><AppointmentFacts appointment={receipt} code/></div>
   <button disabled={busy} onClick={()=>openAppointment(receipt.id,true)}>Ver cita</button>
   <p>Podrás valorar la atención cuando la cita figure como realizada.</p>
   <button className="ghost" disabled={busy} onClick={home}>Volver al inicio</button>
 </>}
 {screen==='appointments'&&<>
   {appointments.length===0&&<p>No hay citas registradas.</p>}
   {appointments.map(appointment=><article key={appointment.id} className="panel light">
     <AppointmentFacts appointment={appointment}/>
     {!pro&&appointment.valorada&&<p className="muted">Valoración registrada</p>}
     <button className="secondary" disabled={busy} onClick={()=>openAppointment(appointment.id)}>Ver detalle</button>
   </article>)}
 </>}
 {screen==='appointment'&&currentAppointment&&<>
   <div className="panel"><AppointmentFacts appointment={currentAppointment} code/></div>
   {currentAppointment.contexto_autorizado&&<details className="panel light">
     <summary>Resumen compartido</summary><p>{currentAppointment.contexto_autorizado}</p>
   </details>}
   {pro&&currentAppointment.pago_estado==='pendiente'&&<button disabled={busy} onClick={()=>{
     if(window.confirm('¿Confirmas que recibiste el pago de esta cita?'))updateAppointment('pago/confirmar','Pago recibido registrado.');
   }}>Registrar pago recibido</button>}
   {pro&&currentAppointment.estado==='confirmada'&&<button className="secondary" disabled={busy} onClick={()=>{
     if(window.confirm('¿Confirmas que la atención ya se realizó?'))updateAppointment('realizar','Cita marcada como realizada.');
   }}>Marcar como realizada</button>}
   {!pro&&currentAppointment.pago_estado==='pendiente'&&<p>Coordina el pago directamente con tu profesional.</p>}
   {!pro&&currentAppointment.estado==='realizada'&&(currentAppointment.valorada?<p className="muted">Valoración registrada</p>:<button onClick={()=>{
     Rating(0);Comment('');go('review');
   }}>Valorar atención</button>)}
   {!pro&&currentAppointment.estado!=='realizada'&&<p>La valoración estará disponible después de la atención.</p>}
 </>}
 {screen==='review'&&currentAppointment&&<form onSubmit={saveReview}>
   <p>{currentAppointment.nombre}</p>
   <fieldset className="star-rating">
     <legend>Califica la atención de 1 a 5 estrellas</legend>
     {[1,2,3,4,5].map(value=><label key={value} className={value<=rating?'selected':''}>
       <input className="sr" type="radio" name="rating" value={value} checked={rating===value} onChange={()=>Rating(value)} required/>
       <span aria-hidden="true">★</span>
       <span className="sr">{value} {value===1?'estrella':'estrellas'}</span>
     </label>)}
   </fieldset>
   <label>Comentario de la atención
     <textarea value={comment} onChange={event=>Comment(event.target.value)} maxLength={500}/>
   </label>
   <p className="muted">El comentario es opcional y será visible sin tu nombre. Evita incluir datos personales o de salud.</p>
   <button disabled={busy||!rating}>Guardar valoración</button>
 </form>}
 </section>
 <footer><span>MenteU · Bienestar universitario</span>{logged&&<button className="ghost" disabled={busy} onClick={logout}>Cerrar sesión</button>}</footer>
 </main></div>
}
createRoot(document.getElementById('root')).render(<App/>);
