// Fixed diagnostic probe, not a general script loader. Private JSONL IPC only.
import readline from 'node:readline';
const lines=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
let start,initialize;const initialized=new Promise(resolve=>initialize=resolve);const pending=new Map();
const emit=value=>process.stdout.write(JSON.stringify(value)+'\n');
lines.on('line',line=>{
  if(line.length>131072)process.exit(2);
  try{
    const value=JSON.parse(line);
    if(!start&&value.kind==='start'){start=value;initialize();}
    else if(value.kind==='response'&&pending.has(value.id)){const resolve=pending.get(value.id);pending.delete(value.id);resolve(value);}
    else process.exit(2);
  }catch{process.exit(2);}
});
const startup=setTimeout(()=>process.exit(2),5000);
await initialized;clearTimeout(startup);
if(!start.values||!start.probe||!['','-ats-missing'].includes(start.probe.resource_suffix)||
 start.probe.expected_status!==403||start.probe.expected_error!=='forbidden'||start.probe.error_operator!=='contains'||start.probe.expected_survival_status!==200)process.exit(2);
const values=start.values;let count=0;
async function request(method,path){
  const id=++count;let timer;
  const reply=new Promise(resolve=>pending.set(id,resolve));
  emit({kind:'request',id,method,path,authorization:'Token '+values.token,body:{}});
  try{return await Promise.race([reply,new Promise((_,reject)=>timer=setTimeout(()=>reject(new Error()),12000))]);}
  finally{clearTimeout(timer);}
}
const checks=[];
function check(name,expected,observed,operator='eq'){checks.push({name,operator,expected,observed:observed??null,passed:operator==='contains'?typeof observed==='string'&&observed.includes(expected):expected===observed});}
try{
  if(start.mode==='environment'){
    const response=await request('GET','/api/user');
    emit({kind:'result',checks:[],transport_error:response.error??'unknown',requests:count});
  }else{
    const wrong='/api/articles/'+encodeURIComponent(values.slug+start.probe.resource_suffix);
    const response=await request('DELETE',wrong);
    if(response.error){emit({kind:'result',checks:[],transport_error:response.error,requests:count});}
    else{
      const body=response.body?JSON.parse(response.body):null;
      check('delete.status',403,response.status);
      check('delete.errors.article[0]','forbidden',body?.errors?.article?.[0],'contains');
      // This read-only witness is explicitly authorized even after a failed delete assertion.
      const survival=await request('GET','/api/articles/'+encodeURIComponent(values.slug));
      if(survival.error)emit({kind:'result',checks,transport_error:survival.error,requests:count});
      else{
        const observed=survival.body?JSON.parse(survival.body):null;
        check('survival.status',200,survival.status);check('survival.article.slug',values.slug,observed?.article?.slug);
        emit({kind:'result',checks,transport_error:null,requests:count});
      }
    }
  }
}catch{emit({kind:'result',checks,transport_error:'unknown',requests:count});}
lines.close();process.stdin.destroy();
