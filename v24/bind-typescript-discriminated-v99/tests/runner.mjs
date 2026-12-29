import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
const { report }=await import(pathToFileURL(resolve(process.argv[2],"report.mjs")).href);
const rows=JSON.parse(readFileSync(0,"utf8"));
const out=[];
for(const row of rows){
 try{
  const a=row.map((v,i)=>i===5?v:BigInt(v));
  const value=report(...a);if(typeof value!=="bigint")throw new Error("bad output type");
  out.push({ok:true,value:value.toString()});
 } catch(e){if(typeof e.code!=="string")throw e;out.push({ok:false,code:e.code});}
}
process.stdout.write(JSON.stringify(out));
