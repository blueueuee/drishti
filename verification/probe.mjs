import {getLlama,LlamaCompletion} from "node-llama-cpp";
import http from "node:http";
const llama=await getLlama({gpu:false,build:"never"});
const model=await llama.loadModel({modelPath:"./model.gguf"});
const ctx=await model.createContext({contextSize:4096,threads:1});
const seq=ctx.getSequence(), comp=new LlamaCompletion({contextSequence:seq});
const plain=await llama.getGrammarFor("json");
async function answer(body){
 await seq.clearHistory();
 let grammar=plain;
 if(process.env.STRUCTURED==="1"){
   const menu=body.prompt.startsWith('Select the next read')?JSON.parse(body.prompt.slice(body.prompt.indexOf('{'))).sources:null;
   const properties=menu?{source:{enum:Object.keys(menu)},rules:{type:'array',items:{enum:[...new Set(Object.values(menu).flatMap(x=>Object.keys(x)))]},minItems:1,maxItems:1}}:{class:{enum:Array.from({length:9},(_,i)=>'F'+(i+1))}};
   grammar=await llama.createGrammarForJsonSchema({type:'object',properties});
 }
 const prompt='<|im_start|>user\n'+body.prompt+' /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n';
 const start=seq.tokenMeter.getState();
 const response=await comp.generateCompletion(model.tokenize(prompt,true),{grammar,maxTokens:48,temperature:0,seed:41});
 const diff=seq.tokenMeter.diff(start);
 console.log(response,diff);
 return {response,prompt_eval_count:diff.usedInputTokens,eval_count:diff.usedOutputTokens}
}
let pending=Promise.resolve();
http.createServer(async(req,res)=>{let data='';for await(const chunk of req)data+=chunk;
 pending=pending.then(async()=>{try{res.end(JSON.stringify(await answer(JSON.parse(data))))}catch(e){console.error(e);res.writeHead(500);res.end()}})
}).listen(11434,'127.0.0.1',()=>console.log('ready'))
