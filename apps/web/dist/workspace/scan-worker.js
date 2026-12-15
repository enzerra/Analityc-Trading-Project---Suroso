importScripts('scan.js');
self.onmessage=({data})=>{
 try{
  const {rows,patterns,kind,threshold,horizon,move}=data;
  self.postMessage({matches:scan(rows,patterns,kind,threshold,horizon,move)});
 }catch(error){self.postMessage({error:error.message})}
};
