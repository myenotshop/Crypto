'use strict';
// Healthy synthetic storage, only for VM tests not exercising a storage fault.
exports.memoryStorage=()=>{
 const data=new Map();
 return {get length(){return data.size},key:i=>[...data.keys()][i]??null,getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(String(k),String(v)),removeItem:k=>data.delete(k)};
};
