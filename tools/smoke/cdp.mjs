// usage: node cdp.mjs <port> <url substring> <js expression>
const [,,port,match,expr]=process.argv;
const list=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const t=list.find(x=>x.url.includes(match)); if(!t){console.log('no target',list.map(x=>x.type+' '+x.url.slice(0,90)));process.exit(2)}
const ws=new WebSocket(t.webSocketDebuggerUrl); setTimeout(()=>{console.log('timeout');process.exit(3)},15000);
ws.onopen=()=>ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:expr,awaitPromise:true,returnByValue:true,userGesture:true}}));
ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id===1){console.log(JSON.stringify(m.result.result?.value??m.result,null,1));ws.close();process.exitCode=0;setTimeout(()=>process.exit(0),50)}};
