// hearing loss at 3.1 kHz (ISO 7029 median, averaged over sex)
const table=[[20,0],[40,3],[60,15],[70,26],[80,40]];
export const loss=a=>{for(let i=1;i<table.length;i++){const[a0,l0]=table[i-1],[a1,l1]=table[i];if(a<=a1)return l0+(l1-l0)*(a-a0)/(a1-a0)}return 40};
// rolling counter
document.getElementById('num').innerHTML='<div class="col"><div></div></div>'.repeat(2)+'<small>dBA</small>';
const cols=[...document.getElementById('num').querySelectorAll('.col>div')];cols.forEach(c=>c.innerHTML=[...'0123456789-'].map(d=>`<span>${d}</span>`).join(''));
export function setNum(n){const d=n==null?[10,10]:[Math.floor(n/10),n%10];cols.forEach((c,i)=>c.style.transform=`translateY(${-64*d[i]}px)`)}
