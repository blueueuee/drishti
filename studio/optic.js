// Blender mesh attributes: XYZ, face normal, finish and axial group.
const vertex = `#version 300 es
in vec3 position, normal;
in float finish, group;
uniform vec4 pose;
out vec3 N, P, L;
out float M;
void main(){
  float a=pose.x,b=pose.y,c=pose.z+group*pose.w*.42;
  mat3 R=mat3(cos(a),0.,-sin(a),0.,1.,0.,sin(a),0.,cos(a))*
         mat3(1.,0.,0.,0.,cos(b),sin(b),0.,-sin(b),cos(b))*
         mat3(cos(c),sin(c),0.,-sin(c),cos(c),0.,0.,0.,1.);
  L=position; M=finish;
  N=R*normal;
  P=R*(position+vec3(0.,0.,group*pose.w));
  gl_Position=vec4(P.xy*(.53-pose.w*.11),-P.z*.26,1.-P.z*.049);
}`
const fragment = `#version 300 es
precision highp float;
in vec3 N, P, L;
in float M;
out vec4 pixel;
float stripe(float x,float width){return exp(-x*x/width);}
vec3 studio(vec3 v){
  float x=v.x,y=v.y,z=v.z;
  vec3 outColor=vec3(.05,.058,.076)+vec3(.24,.27,.32)*max(y,0.);
  outColor+=vec3(1.,.99,.95)*stripe(y-.54+x*.28,.024);
  outColor+=vec3(.65,.77,1.)*stripe(x-.67-y*.32,.009);
  outColor+=vec3(.94,.97,1.)*stripe(x+.76+z*.17,.006);
  outColor+=vec3(.32,.41,.57)*stripe(y+.77,.03);
  outColor+=vec3(.62,.67,.76)*stripe(z+.64+x*.38,.042);
  return outColor;
}
void main(){
  vec3 n=normalize(N), eye=normalize(vec3(0.,0.,16.)-P);
  float r=length(L.xy), a=atan(L.y,L.x);
  float grain=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.545);
  float rim=pow(1.-abs(dot(n,eye)),3.);
  vec3 reflection=reflect(-eye,n);
  vec3 col=studio(reflection);
  float light=clamp(.48+.55*dot(n,normalize(vec3(-.45,.86,.33))),.08,1.);
  if(M<.5)col=col*.36+.13*light;
  else if(M<1.5)col=col*.9+.24*light;
  else if(M<2.5)col=col*.14+.077*light;
  else if(M<3.5)col=vec3(.19,.40,.70)+col*.44;
  else if(M<4.5){
    vec2 p=L.xy+P.xy*.025;
    float d=length(p);
    float t=atan(p.y,p.x);
    vec3 glass=vec3(.016,.028,.055);
    glass+=vec3(.055,.20,.42)*stripe(d-.43,.014)*(.68+.16*sin(123.*t)+.12*cos(237.*t));
    glass+=vec3(.20,.43,.75)*stripe(d-.31,.0001);
    glass+=vec3(.18,.30,.46)*stripe(d-.62,.00013);
    glass+=vec3(.06,.16,.32)*stripe(d-.69,.0002);
    vec3 v=normalize(n+vec3(P.xy*.26,0.));
    glass+=vec3(.52,.74,1.)*stripe(v.y+.12+v.x*.27,.012)*smoothstep(.25,.78,d);
    glass+=vec3(.62,.73,.93)*stripe(d-.74,.0003);
    glass+=vec3(.48,.66,.94)*stripe(p.x+.36,.042)*stripe(p.y-.41,.017);
    glass+=vec3(.48,.67,1.)*stripe(p.x-.40,.05)*stripe(p.y+.34,.006);
    col=glass+col*.09;
  }else col=col*.62+.26*light;
  if(abs(M-4.)>.5){
    col+=vec3(.10,.12,.16)*rim;
    col*=.92+.06*cos(r*440.)+.04*grain;
  }
  pixel=vec4(col+grain*.018,1.);
}`

async function build(canvas){
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'})
  if(!gl) return null
  const prog=gl.createProgram()
  for(const [type,src] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
    const s=gl.createShader(type)
    gl.shaderSource(s,src); gl.compileShader(s)
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s))
    gl.attachShader(prog,s)
  }
  gl.linkProgram(prog)
  if(!gl.getProgramParameter(prog,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(prog))
  gl.useProgram(prog)
  const res=await fetch('/optic.bin')
  if(!res.ok) throw Error('Mesh unavailable')
  const buffer=await res.arrayBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
  gl.bufferData(gl.ARRAY_BUFFER,buffer,gl.STATIC_DRAW)
  for(const [attr,n,i] of [['position',3,0],['normal',3,3],['finish',1,6],['group',1,7]]){
    const loc=gl.getAttribLocation(prog,attr)
    gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,gl.FLOAT,false,32,i*4)
  }
  const pose=gl.getUniformLocation(prog,'pose')
  gl.enable(gl.DEPTH_TEST)
  return (yaw,pitch,spin,spread)=>{
    const size=Math.min(1450,Math.round(canvas.clientWidth*Math.min(devicePixelRatio,2)))
    if(!size)return
    if(canvas.width!==size){canvas.width=canvas.height=size;gl.viewport(0,0,size,size)}
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
    gl.uniform4f(pose,yaw,pitch,spin,spread)
    gl.drawArrays(gl.TRIANGLES,0,buffer.byteLength/32)
  }
}

export async function optic(container){
  const canvas=container.querySelector('canvas'), image=container.querySelector('img')
  const motion=matchMedia('(prefers-reduced-motion: reduce)')
  let draw=null, drag=null, x=0,y=0,angle=0,tilt=0,scroll=0,frame=0,expanded=false,visible=true
  let values=[-1.15,.68,-1,.52]
  function tick(){
    frame=0
    if(!visible||!container.clientWidth)return
    const dest=[-.70+angle+x*.19,.38+tilt+y*.18,.17+angle*.37+scroll*1.7,(expanded?.54:.155)+scroll*.32]
    let more=false
    values=dest.map((t,i)=>{
      let delta=t-values[i]
      if(!motion.matches&&Math.abs(delta)>.0007){more=true;return values[i]+delta*.105}
      return t
    })
    if(draw){draw(...values);image.hidden=true}
    else image.style.transform='perspective(850px) rotateY('+((values[0]+.7)*24)+'deg) rotateX('+((values[1]-.38)*22)+'deg) rotate('+values[2]*12+'deg) scale('+(1+values[3]*.13)+')'
    if(more)request()
  }
  function request(){if(!frame)frame=requestAnimationFrame(tick)}
  new IntersectionObserver(([e])=>{visible=e.isIntersecting;request()}).observe(container)
  new ResizeObserver(request).observe(container)
  window.addEventListener('scroll',()=>{scroll=motion.matches?0:Math.min(1,scrollY/innerHeight);request()},{passive:true})
  window.addEventListener('pointermove',e=>{
    if(!visible)return
    if(drag){
      angle=drag.a+(e.clientX-drag.x)*.009
      tilt=Math.max(-1.55,Math.min(1.15,drag.b+(e.clientY-drag.y)*.008))
    }else if(!motion.matches){x=e.clientX/innerWidth*2-1;y=e.clientY/innerHeight*2-1}
    request()
  })
  canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,a:angle,b:tilt};canvas.setPointerCapture(e.pointerId)}
  canvas.onlostpointercapture=()=>drag=null
  canvas.onkeydown=e=>{
    if(!['ArrowRight','ArrowLeft','ArrowUp','ArrowDown','Home'].includes(e.key))return
    e.preventDefault()
    if(e.key==='Home')angle=tilt=0
    else if(e.key==='ArrowLeft'||e.key==='ArrowRight')angle+=e.key==='ArrowRight'?.23:-.23
    else tilt+=e.key==='ArrowUp'?-.2:.2
    request()
  }
  container.querySelector('button').onclick=e=>{
    expanded=!expanded;angle=tilt=0
    e.currentTarget.setAttribute('aria-pressed',expanded)
    e.currentTarget.querySelector('span').textContent=expanded?'Reassemble':'Explode view'
    request()
  }
  canvas.onwebglcontextlost=()=>{draw=null;image.hidden=false;request()}
  try{draw=await build(canvas)}catch(err){console.warn(err.message)}
  if(!draw)container.querySelector('button').hidden=true
  request()
}
