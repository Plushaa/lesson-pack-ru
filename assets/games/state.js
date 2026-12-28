(function(root){
'use strict';
function shuffle(items,random=Math.random){const result=items.slice();for(let i=result.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[result[i],result[j]]=[result[j],result[i]]}return result}
class PairsState{
 constructor(data,random=Math.random){this.data=data;this.deck=shuffle(data.pairs.flatMap(p=>[{id:p.id+'-a',pairId:p.id,side:'a',text:p.left},{id:p.id+'-b',pairId:p.id,side:'b',text:p.right}]),random);this.open=[];this.matched=new Set();this.attempts=0;this.pending=false;this.last=null}
 flip(id){const card=this.deck.find(c=>c.id===id);if(!card||this.pending||this.open.includes(id)||this.matched.has(card.pairId))return {kind:'ignored'};this.open.push(id);if(this.open.length<2)return {kind:'first'};this.attempts++;const other=this.deck.find(c=>c.id===this.open[0]);if(card.pairId===other.pairId){this.matched.add(card.pairId);this.open=[];this.last=this.data.pairs.find(p=>p.id===card.pairId);return {kind:'match',pair:this.last,complete:this.complete}}this.pending=true;return {kind:'miss'}}
 close(){if(!this.pending)return false;this.pending=false;this.open=[];return true}
 get complete(){return this.matched.size===this.data.pairs.length}
}
class SortState{
 constructor(data){this.data=data;this.assignments=new Map();this.locked=new Set();this.checks=0;this.firstScore=null;this.revealed=false;this.lastWrong=[]}
 assign(id,group){if(this.locked.has(id)||!this.data.items.some(i=>i.id===id)||!this.data.groups.some(g=>g.id===group))return false;this.assignments.set(id,group);return true}
 unassign(id){if(this.locked.has(id))return false;return this.assignments.delete(id)}
 check(){if(this.assignments.size!==this.data.items.length)return {kind:'incomplete'};this.checks++;const right=this.data.items.filter(i=>this.assignments.get(i.id)===i.group_id);if(this.firstScore===null)this.firstScore=right.length;right.forEach(i=>this.locked.add(i.id));this.lastWrong=this.data.items.filter(i=>!this.locked.has(i.id));this.lastWrong.forEach(i=>this.assignments.delete(i.id));return {kind:this.complete?'complete':'retry',correct:right.length,wrong:this.lastWrong.slice()}}
 reveal(){this.revealed=true;this.data.items.forEach(i=>{this.assignments.set(i.id,i.group_id);this.locked.add(i.id)})}
 get complete(){return this.locked.size===this.data.items.length}
}
class BoardState{
 constructor(data,teamNames){this.data=data;this.teams=teamNames.map(name=>({name,score:0}));this.results=new Map();this.history=[];this.active=null;this.revealed=false;this.turn=0}
 open(id){if(!this.data.questions.some(q=>q.id===id))return false;this.active=id;this.revealed=this.results.has(id);return true}
 reveal(){if(!this.active)return false;this.revealed=true;return true}
 award(team){if(!this.active||!this.revealed||this.results.has(this.active)||team!==null&&(!Number.isInteger(team)||!this.teams[team]))return false;const q=this.data.questions.find(q=>q.id===this.active);const result={id:this.active,team,points:team===null?0:q.points,turnBefore:this.turn};if(team!==null)this.teams[team].score+=q.points;this.results.set(q.id,result);this.history.push(result);this.turn=(this.turn+1)%this.teams.length;this.active=null;this.revealed=false;return true}
 undo(){const last=this.history.pop();if(!last)return false;if(last.team!==null)this.teams[last.team].score-=last.points;this.results.delete(last.id);this.turn=last.turnBefore;this.active=null;this.revealed=false;return true}
 get complete(){return this.results.size===this.data.questions.length}
}
const api={shuffle,PairsState,SortState,BoardState};if(typeof module!=='undefined'&&module.exports)module.exports=api;root.LessonGames=api;
})(typeof globalThis!=='undefined'?globalThis:this);
