#include <bits/stdc++.h>
using namespace std;
const int ST=2,INF=1e9;
int W,H,N,ox,oy;
struct Pad{double x,y,w,h;int both;string ref;};
struct Track{int a,b;};
struct Net{string name;int pri,w;vector<Pad> pads;vector<Track> tracks;vector<int> vias;int left=0;};
map<string,Net> nets;
vector<int>dist_,parent_,goal,visited;
vector<unsigned char>fixed_,via_,copper,blockvia;
vector<int>hist_,penalty;
vector<int>delta;
int xof(int a){return a%W*ST+ox;}
int yof(int a){return a%N/W*ST+oy;}
int point(double x,double y,int z=0){return lround((x-ox)/ST)+W*lround((y-oy)/ST)+z*N;}
void box(double x,double y,double w,double h,double r,vector<unsigned char>&v,int z,int val=1){
 int x0=max(0,(int)((x-w-r-ox)/ST)),x1=min(W-1,(int)((x+w+r-ox)/ST)),y0=max(0,(int)((y-h-r-oy)/ST)),y1=min(H-1,(int)((y+h+r-oy)/ST));
 for(int i=y0;i<=y1;i++)for(int j=x0;j<=x1;j++){
  double dx=max(0.,abs(j*ST+ox-x)-w),dy=max(0.,abs(i*ST+oy-y)-h);
  if(dx*dx+dy*dy<r*r)v[z*N+i*W+j]=val;
 }
}
void stamp(int a,int b,double r,vector<unsigned char>&v,int z){
 int x0=xof(a),y0=yof(a),x1=xof(b),y1=yof(b);
 if(x0==x1 || y0==y1){box((x0+x1)*.5,(y0+y1)*.5,abs(x0-x1)*.5,abs(y0-y1)*.5,r,v,z);return;}
 int sx=x1>x0?1:-1,sy=y1>y0?1:-1;
 for(int i=0;i<=abs(x1-x0);i+=ST)box(x0+sx*i,y0+sy*i,0,0,r+.06,v,z);
}
void prepare(Net& me){
 fill(fixed_.begin(),fixed_.end(),0);fill(via_.begin(),via_.end(),0);
 fill(copper.begin(),copper.end(),0);fill(blockvia.begin(),blockvia.end(),0);
 if(me.name=="UART_RXD"||me.name=="UART_TXD")box(850,1300,250,102,10,fixed_,0);
 for(auto& [n,net]:nets){
  bool own=&net==&me;
  for(auto& p:net.pads){
   if(!own)for(int z=0;z<=p.both;z++)box(p.x,p.y,p.w,p.h,6.25+me.w/2.,fixed_,z);
   box(p.x,p.y,p.w,p.h,own?14:18.4,via_,0);
  }
  if(!own)for(auto t:net.tracks){
   stamp(t.a,t.b,6.23+(me.w+net.w)/2.,copper,t.a/N);
   stamp(t.a,t.b,18.25+net.w/2.,blockvia,0);
  }
  for(auto a:net.vias){
   if(!own){
    for(int z:{0,1})box(xof(a),yof(a),0,0,18.3+me.w/2.,copper,z);
    box(xof(a),yof(a),0,0,30.25,blockvia,0);
   }else box(xof(a),yof(a),0,0,26.,via_,0);
  }
 }
}
struct Node{int score,a,d;bool operator<(const Node& q)const{return score==q.score?d<q.d:score>q.score;}};
bool findpath(Net&net,const Pad&p,const vector<int>&tree,int weight,bool allowvia,bool ground=false){
 priority_queue<Node>q;
 for(int a:visited)dist_[a]=INF;visited.clear();
 for(int a:tree)goal[a]=1;
 int minx=W,miny=H,maxx=0,maxy=0;
 for(int a:tree){minx=min(minx,a%W);maxx=max(maxx,a%W);miny=min(miny,a%N/W);maxy=max(maxy,a%N/W);}
 auto push=[&](int a,int d,int from){
  if(dist_[a]<=d)return;
  int x=a%W,y=a%N/W,dx=max({minx-x,0,x-maxx}),dy=max({miny-y,0,y-maxy});
  int h=ground?0:(10*max(dx,dy)+4*min(dx,dy));
  if(dist_[a]==INF)visited.push_back(a);
  parent_[a]=from;dist_[a]=d;q.push({d+int(h*1.10),a,d});
 };
 for(int z=0;z<=p.both;z++){
  int a=point(p.x,p.y,z);if(!fixed_[a] && (!copper[a]||weight<INF))push(a,0,-1);
 }
 int result=-1;
 while(!q.empty()){
  auto cur=q.top();q.pop();int a=cur.a,d=cur.d;
  if(dist_[a]!=d)continue;
  if(ground?(!via_[a%N]&&!blockvia[a%N]):bool(goal[a])){result=a;break;}
  if(ground&&d>640)break;
  int x=a%W,y=a%N/W,old=parent_[a]<0?0:a-parent_[a];
  if(x<10||y<10||x>=W-10||y>=H-10)continue;
  for(int i=0;i<8;i++){
   int b=a+delta[i];if(fixed_[b]||(copper[b]&&weight==INF))continue;
   int cost=(i<4?10:14)+((old!=0 && old!=delta[i]&&abs(old)!=N)?34:0);
   if(copper[b])cost+=weight;
   if(ground==false)cost+=hist_[b];
   if(b>=N)cost+=1;
   push(b,d+cost,a);
  }
  if(allowvia&&!via_[a%N]&&(!blockvia[a%N]||weight!=INF) && x>=14&&y>=14&&x<W-14&&y<H-14){
   int b=(a+N)%(2*N);
   if(!fixed_[b]&&(!copper[b]||weight!=INF))push(b,d+((net.name=="NRST"||net.name=="PA0"||net.name=="TFT_SCL")?1180:510)+(blockvia[a%N]?weight*8:0),a);
  }
 }
 for(int a:tree)goal[a]=0;
 if(result<0)return false;
 if(ground){
  net.vias.push_back(result%N);box(xof(result),yof(result),0,0,26.,via_,0);
 }
 int a=result;
 while(parent_[a]>=0){
  int b=parent_[a];int dir=b-a;
  if(abs(dir)==N){net.vias.push_back(a%N);box(xof(a),yof(a),0,0,26.,via_,0);}
  else{
   while(parent_[b]>=0 && parent_[b]-b==dir)b=parent_[b];
   net.tracks.push_back({a,b});
  }
  a=b;
 }
 return true;
}
int route(Net& n,int weight){
 n.tracks.clear();n.vias.clear();n.left=0;
 prepare(n);
 bool top=n.pri<2;
 vector<int>tree;
 vector<Pad> todo=n.pads;
 auto add=[&](const Pad&p){for(int z=0;z<=p.both;z++)tree.push_back(point(p.x,p.y,z));};
 add(todo.front());todo.erase(todo.begin());
 while(!todo.empty()){
  int best=INT_MAX,id=0;
  for(int i=0;i<(int)todo.size();i++)for(int a:tree){
   int x=xof(a)-todo[i].x,y=yof(a)-todo[i].y;int d=x*x+y*y;
   if(d<best){id=i;best=d;}
  }
  Pad p=todo[id];todo.erase(todo.begin()+id);
  int start=n.tracks.size();
  if(!findpath(n,p,tree,weight,!top)){n.left++;continue;}
  add(p);
  for(int j=start;j<(int)n.tracks.size();j++){
   auto [a,b]=n.tracks[j];int steps=max(abs(xof(a)-xof(b)),abs(yof(a)-yof(b)))/ST;
   for(int i=0;i<=steps;i++)tree.push_back(a+i*((b-a)/steps));
  }
 }
 return n.left;
}
int conflict(Net& n){
 prepare(n);int count=0;
 for(auto t:n.tracks){
  int a=t.a,b=t.b,len=max(abs(xof(a)-xof(b)),abs(yof(a)-yof(b)))/ST;
  for(int j=0;j<=len;j++){
   int p=a+j*((b-a)/len);
   if(copper[p]){count++;hist_[p]+=35;for(int delta_:delta)hist_[p+delta_]+=12;}
  }
 }
 for(int a:n.vias)if(blockvia[a]){count+=10;hist_[a]+=80;hist_[a+N]+=80;}
 return count;
}
int main(){
 int xmax,ymax;cin>>ox>>oy>>xmax>>ymax;W=(xmax-ox)/ST+1;H=(ymax-oy)/ST+1;N=W*H;
 dist_.assign(2*N,INF);parent_.resize(2*N);goal.resize(2*N);fixed_.resize(2*N);via_.resize(N);copper.resize(2*N);blockvia.resize(N);hist_.resize(2*N);delta={1,-1,W,-W,W+1,W-1,1-W,-1-W};
 string n,ref;double x,y,w,h;int both,pri,width;
 while(cin>>n>>ref>>x>>y>>w>>h>>both>>pri>>width){
  Net &net=nets[n];net.name=n;net.pri=pri;net.w=width;net.pads.push_back({x,y,w*.5,h*.5,both,ref});
 }
 if(oy<0){
  auto&g=nets["GND"];g.vias={point(1042,-518),point(1468,-630)};
  g.tracks={{point(1042,-572),point(1042,-518)},{point(1432,-630),point(1468,-630)}};
 }
 if(!oy){
  auto& rx=nets["UART_RXD"];auto& tx=nets["UART_TXD"];
  rx.tracks={{point(936,1154),point(936,1118)},{point(936,1118),point(650,832)},{point(650,832),point(610,832)},{point(610,832),point(550,772)},{point(550,772),point(550,740)}};
  tx.tracks={{point(954,1154),point(954,1108)},{point(954,1108),point(600,754)},{point(600,754),point(600,740)}};
 }
 vector<Net*> todo,all;
 for(auto&[n,net]:nets)if(n!="GND"&&n!="_"&&net.pads.size()>1&&net.tracks.empty())todo.push_back(&net);
 sort(todo.begin(),todo.end(),[](auto a,auto b){return a->pri==b->pri?a->pads.size()<b->pads.size():a->pri<b->pri;});
 all=todo;
 int best=INT_MAX;map<string,Net> winner;
 for(int round=0;round<45;round++){
  vector<Net*>bad;
  int weight=round>=35?INF:45+round*10;
  for(auto n:todo)if(round==0||n->pri>=2){
   if(!oy && round==0 && n->pri>=2 && nets["GND"].vias.empty()){
    Net&g=nets["GND"];prepare(g);
    set<string>critical={"X1.2","X1.4","C12.2","U5.15","U5.31","U5.63","R14.2","R10.2","R12.1","C6.2","C8.2"};
    for(auto&p:g.pads)if(critical.count(p.ref))findpath(g,p,{},INF,false,true);
    auto tie=[&](string a,string b){
     Pad p{},q{};for(auto&r:g.pads){if(r.ref==a)p=r;if(r.ref==b)q=r;}
     vector<int>dst={point(q.x,q.y)};
     if(q.both)dst.push_back(point(q.x,q.y,1));
     if(!findpath(g,p,dst,INF,true))cerr<<"tie missing "<<a<<" "<<b<<endl;
    };
    tie("Q1.2","R14.2");tie("R10.2","R14.2");g.tracks.push_back({point(758,1558,1),point(780,1580,1)});g.tracks.push_back({point(780,1580,1),point(898,1580,1)});
   }
   route(*n,n->pri<2?INF:weight);
  }
  int sum=0;
  for(auto n:all){
   int c=conflict(*n);sum+=c+n->left*2000;
   if((c||n->left)&&n->pri>=2)bad.push_back(n);
  }
  if(sum<best){best=sum;winner=nets;}
  cerr<<round<<" "<<sum<<" ";for(auto n:bad)cerr<<n->name<<"/"<<n->left<<" ";cerr<<endl;
  if(!sum||bad.empty())break;
  todo=bad;reverse(todo.begin(),todo.end());
  if(round>=36)break;
 }
 if(best>0){
  for(auto n:all)if(n->pri>=2&&conflict(*n))route(*n,INF);
 }else nets=winner;
 Net&g=nets["GND"];prepare(g);
 for(auto& p:g.pads)if(!p.both){
  bool done=false;for(auto t:g.tracks)if(t.a==point(p.x,p.y)||t.b==point(p.x,p.y))done=true;
  if(!done)findpath(g,p,{},INF,false,true);
 }
 if(!oy){
  vector<int> dest;
  for(int a:g.vias)if(yof(a)<1100||xof(a)>1280||yof(a)>2090||xof(a)<320){dest.push_back(a);dest.push_back(a+N);}
  for(auto& p:g.pads)if(p.both){dest.push_back(point(p.x,p.y));dest.push_back(point(p.x,p.y,1));}
  set<string> need={"C20.2","X1.4","C5.2","U5.15","C12.2","C6.2","U5.31","R12.1","R14.2","Q1.2","X1.2","U5.63","R10.2"};
  auto list=g.vias;

  for(auto&p:g.pads)if(need.count(p.ref)){
   int first=g.tracks.size();
   Pad src=p;
   for(int a:list)if(hypot(p.x-xof(a),p.y-yof(a))<48){
    for(auto t:g.tracks)if(t.a==a && t.b==point(p.x,p.y))src={double(xof(a)),double(yof(a)),0,0,1,"via"};
   }
   if(!findpath(g,src,dest,INF,true))cerr<<"ground pending "<<p.ref<<endl;
   else{
    for(int j=first;j<(int)g.tracks.size();j++){
     auto [a,b]=g.tracks[j];int steps=max(abs(xof(a)-xof(b)),abs(yof(a)-yof(b)))/ST;
     for(int i=0;i<=steps;i++)dest.push_back(a+i*((b-a)/steps));
    }
   }
  }
 }
 for(auto&[n,net]:nets){
  if(net.left)cerr<<"unrouted "<<n<<" "<<net.left<<endl;
  for(auto [a,b]:net.tracks)cout<<n<<" "<<net.w<<" "<<a/N+1<<" "<<xof(a)<<" "<<yof(a)<<" "<<xof(b)<<" "<<yof(b)<<"\n";
  for(auto a:net.vias)cout<<n<<" 0 0 "<<xof(a)<<" "<<yof(a)<<" 0 0\n";
 }
}
