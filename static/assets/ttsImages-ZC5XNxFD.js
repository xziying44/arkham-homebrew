import{H as b,G as e,aB as G,aC as H,Z as W,Y as x,I as B,d as L,b0 as K,h as n,cW as N,O as U,P as E,cX as X,c as M,S as T,T as Y,aT as Z}from"./index-C_cUyAK1.js";import{a2 as q}from"./WorkspacePage-BlRLyzA2.js";function D(t,i="default",c=[]){const{children:a}=t;if(a!==null&&typeof a=="object"&&!Array.isArray(a)){const s=a[i];if(typeof s=="function")return s()}return c}const J=b([e("descriptions",{fontSize:"var(--n-font-size)"},[e("descriptions-separator",`
 display: inline-block;
 margin: 0 8px 0 2px;
 `),e("descriptions-table-wrapper",[e("descriptions-table",[e("descriptions-table-row",[e("descriptions-table-header",{padding:"var(--n-th-padding)"}),e("descriptions-table-content",{padding:"var(--n-td-padding)"})])])]),W("bordered",[e("descriptions-table-wrapper",[e("descriptions-table",[e("descriptions-table-row",[b("&:last-child",[e("descriptions-table-content",{paddingBottom:0})])])])])]),x("left-label-placement",[e("descriptions-table-content",[b("> *",{verticalAlign:"top"})])]),x("left-label-align",[b("th",{textAlign:"left"})]),x("center-label-align",[b("th",{textAlign:"center"})]),x("right-label-align",[b("th",{textAlign:"right"})]),x("bordered",[e("descriptions-table-wrapper",`
 border-radius: var(--n-border-radius);
 overflow: hidden;
 background: var(--n-merged-td-color);
 border: 1px solid var(--n-merged-border-color);
 `,[e("descriptions-table",[e("descriptions-table-row",[b("&:not(:last-child)",[e("descriptions-table-content",{borderBottom:"1px solid var(--n-merged-border-color)"}),e("descriptions-table-header",{borderBottom:"1px solid var(--n-merged-border-color)"})]),e("descriptions-table-header",`
 font-weight: 400;
 background-clip: padding-box;
 background-color: var(--n-merged-th-color);
 `,[b("&:not(:last-child)",{borderRight:"1px solid var(--n-merged-border-color)"})]),e("descriptions-table-content",[b("&:not(:last-child)",{borderRight:"1px solid var(--n-merged-border-color)"})])])])])]),e("descriptions-header",`
 font-weight: var(--n-th-font-weight);
 font-size: 18px;
 transition: color .3s var(--n-bezier);
 line-height: var(--n-line-height);
 margin-bottom: 16px;
 color: var(--n-title-text-color);
 `),e("descriptions-table-wrapper",`
 transition:
 background-color .3s var(--n-bezier),
 border-color .3s var(--n-bezier);
 `,[e("descriptions-table",`
 width: 100%;
 border-collapse: separate;
 border-spacing: 0;
 box-sizing: border-box;
 `,[e("descriptions-table-row",`
 box-sizing: border-box;
 transition: border-color .3s var(--n-bezier);
 `,[e("descriptions-table-header",`
 font-weight: var(--n-th-font-weight);
 line-height: var(--n-line-height);
 display: table-cell;
 box-sizing: border-box;
 color: var(--n-th-text-color);
 transition:
 color .3s var(--n-bezier),
 background-color .3s var(--n-bezier),
 border-color .3s var(--n-bezier);
 `),e("descriptions-table-content",`
 vertical-align: top;
 line-height: var(--n-line-height);
 display: table-cell;
 box-sizing: border-box;
 color: var(--n-td-text-color);
 transition:
 color .3s var(--n-bezier),
 background-color .3s var(--n-bezier),
 border-color .3s var(--n-bezier);
 `,[B("content",`
 transition: color .3s var(--n-bezier);
 display: inline-block;
 color: var(--n-td-text-color);
 `)]),B("label",`
 font-weight: var(--n-th-font-weight);
 transition: color .3s var(--n-bezier);
 display: inline-block;
 margin-right: 14px;
 color: var(--n-th-text-color);
 `)])])])]),e("descriptions-table-wrapper",`
 --n-merged-th-color: var(--n-th-color);
 --n-merged-td-color: var(--n-td-color);
 --n-merged-border-color: var(--n-border-color);
 `),G(e("descriptions-table-wrapper",`
 --n-merged-th-color: var(--n-th-color-modal);
 --n-merged-td-color: var(--n-td-color-modal);
 --n-merged-border-color: var(--n-border-color-modal);
 `)),H(e("descriptions-table-wrapper",`
 --n-merged-th-color: var(--n-th-color-popover);
 --n-merged-td-color: var(--n-td-color-popover);
 --n-merged-border-color: var(--n-border-color-popover);
 `))]),V="DESCRIPTION_ITEM_FLAG";function Q(t){return typeof t=="object"&&t&&!Array.isArray(t)?t.type&&t.type[V]:!1}const ee=Object.assign(Object.assign({},E.props),{title:String,column:{type:Number,default:3},columns:Number,labelPlacement:{type:String,default:"top"},labelAlign:{type:String,default:"left"},separator:{type:String,default:":"},size:{type:String,default:"medium"},bordered:Boolean,labelClass:String,labelStyle:[Object,String],contentClass:String,contentStyle:[Object,String]}),ne=L({name:"Descriptions",props:ee,slots:Object,setup(t){const{mergedClsPrefixRef:i,inlineThemeDisabled:c}=U(t),a=E("Descriptions","-descriptions",J,X,t,i),s=M(()=>{const{size:d,bordered:h}=t,{common:{cubicBezierEaseInOut:g},self:{titleTextColor:C,thColor:P,thColorModal:r,thColorPopover:z,thTextColor:f,thFontWeight:$,tdTextColor:R,tdColor:j,tdColorModal:_,tdColorPopover:o,borderColor:v,borderColorModal:I,borderColorPopover:p,borderRadius:m,lineHeight:y,[T("fontSize",d)]:w,[T(h?"thPaddingBordered":"thPadding",d)]:u,[T(h?"tdPaddingBordered":"tdPadding",d)]:S}}=a.value;return{"--n-title-text-color":C,"--n-th-padding":u,"--n-td-padding":S,"--n-font-size":w,"--n-bezier":g,"--n-th-font-weight":$,"--n-line-height":y,"--n-th-text-color":f,"--n-td-text-color":R,"--n-th-color":P,"--n-th-color-modal":r,"--n-th-color-popover":z,"--n-td-color":j,"--n-td-color-modal":_,"--n-td-color-popover":o,"--n-border-radius":m,"--n-border-color":v,"--n-border-color-modal":I,"--n-border-color-popover":p}}),l=c?Y("descriptions",M(()=>{let d="";const{size:h,bordered:g}=t;return g&&(d+="a"),d+=h[0],d}),s,t):void 0;return{mergedClsPrefix:i,cssVars:c?void 0:s,themeClass:l?.themeClass,onRender:l?.onRender,compitableColumn:Z(t,["columns","column"]),inlineThemeDisabled:c}},render(){const t=this.$slots.default,i=t?K(t()):[];i.length;const{contentClass:c,labelClass:a,compitableColumn:s,labelPlacement:l,labelAlign:d,size:h,bordered:g,title:C,cssVars:P,mergedClsPrefix:r,separator:z,onRender:f}=this;f?.();const $=i.filter(o=>Q(o)),R={span:0,row:[],secondRow:[],rows:[]},_=$.reduce((o,v,I)=>{const p=v.props||{},m=$.length-1===I,y=["label"in p?p.label:D(v,"label")],w=[D(v)],u=p.span||1,S=o.span;o.span+=u;const A=p.labelStyle||p["label-style"]||this.labelStyle,O=p.contentStyle||p["content-style"]||this.contentStyle;if(l==="left")g?o.row.push(n("th",{class:[`${r}-descriptions-table-header`,a],colspan:1,style:A},y),n("td",{class:[`${r}-descriptions-table-content`,c],colspan:m?(s-S)*2+1:u*2-1,style:O},w)):o.row.push(n("td",{class:`${r}-descriptions-table-content`,colspan:m?(s-S)*2:u*2},n("span",{class:[`${r}-descriptions-table-content__label`,a],style:A},[...y,z&&n("span",{class:`${r}-descriptions-separator`},z)]),n("span",{class:[`${r}-descriptions-table-content__content`,c],style:O},w)));else{const k=m?(s-S)*2:u*2;o.row.push(n("th",{class:[`${r}-descriptions-table-header`,a],colspan:k,style:A},y)),o.secondRow.push(n("td",{class:[`${r}-descriptions-table-content`,c],colspan:k,style:O},w))}return(o.span>=s||m)&&(o.span=0,o.row.length&&(o.rows.push(o.row),o.row=[]),l!=="left"&&o.secondRow.length&&(o.rows.push(o.secondRow),o.secondRow=[])),o},R).rows.map(o=>n("tr",{class:`${r}-descriptions-table-row`},o));return n("div",{style:P,class:[`${r}-descriptions`,this.themeClass,`${r}-descriptions--${l}-label-placement`,`${r}-descriptions--${d}-label-align`,`${r}-descriptions--${h}-size`,g&&`${r}-descriptions--bordered`]},C||this.$slots.header?n("div",{class:`${r}-descriptions-header`},C||q(this,"header")):null,n("div",{class:`${r}-descriptions-table-wrapper`},n("table",{class:`${r}-descriptions-table`},n("tbody",null,l==="top"&&n("tr",{class:`${r}-descriptions-table-row`,style:{visibility:"collapse"}},N(s*2,n("td",null))),_))))}}),te={label:String,span:{type:Number,default:1},labelClass:String,labelStyle:[Object,String],contentClass:String,contentStyle:[Object,String]},se=L({name:"DescriptionsItem",[V]:!0,props:te,slots:Object,render(){return null}});function F(t){return!!t&&/^https?:\/\/[^/]+\/api\/image-host\/steam\//i.test(t)}function le(t){return F(t)||!!t?.startsWith("file:///")}function ie(t){if(!t||F(t))return!1;try{const i=new URL(t);return["http:","https:"].includes(i.protocol)&&!["steamcommunity.com","www.steamcommunity.com"].includes(i.hostname)}catch{return!1}}export{ne as _,se as a,le as b,F as c,ie as i};
