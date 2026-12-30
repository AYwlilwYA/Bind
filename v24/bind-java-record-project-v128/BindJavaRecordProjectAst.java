import com.sun.source.tree.*;
import com.sun.source.util.*;
import javax.lang.model.element.*;
import javax.lang.model.type.*;
import javax.lang.model.util.*;
import javax.tools.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/** Read actual attributed javac AST. Never compile or execute analyzed source. */
public final class BindJavaRecordProjectAst {
  static final class Refuse extends RuntimeException {
    final String code;
    Refuse(String c,String m){super(m);code=c;}
  }
  static void need(boolean b,String c,String m){if(!b)throw new Refuse(c,m);}
  static Map<String,Object> obj(Object... a){
    Map<String,Object> m=new LinkedHashMap<>();
    for(int i=0;i<a.length;i+=2)m.put((String)a[i],a[i+1]);return m;
  }
  static String quoted(String s){
    StringBuilder b=new StringBuilder("\"");
    for(char c:s.toCharArray()){
      if(c=='"'||c=='\\')b.append('\\').append(c);
      else if(c<32||c>126)b.append(String.format("\\u%04x",(int)c));
      else b.append(c);
    }
    return b.append('"').toString();
  }
  static String json(Object a){
    if(a==null)return "null";
    if(a instanceof String s)return quoted(s);
    if(a instanceof Number||a instanceof Boolean)return a.toString();
    if(a instanceof Map<?,?> m){
      StringJoiner j=new StringJoiner(",","{","}");m.forEach((k,v)->j.add(quoted(k.toString())+":"+json(v)));return j.toString();
    }
    if(a instanceof Collection<?> l){
      StringJoiner j=new StringJoiner(",","[","]");for(Object v:l)j.add(json(v));return j.toString();
    }
    throw new IllegalArgumentException("not JSON");
  }
  static String ident(String x){
    need(x.matches("[A-Za-z_][A-Za-z_0-9]*"),"E_IDENTITY","only ordinary ASCII Java identifiers");return x;
  }
  final Trees trees;final Types types;final Elements elements;CompilationUnitTree unit;TypeElement owner;final SourcePositions positions;
  final LinkedHashMap<TypeElement,String> records=new LinkedHashMap<>();
  final LinkedHashMap<TypeElement,TreePath> owners=new LinkedHashMap<>();
  final LinkedHashMap<TypeElement,List<MethodTree>> allMethods=new LinkedHashMap<>();
  final LinkedHashMap<ExecutableElement,Map<String,Object>> methods=new LinkedHashMap<>();
  final IdentityHashMap<Element,String> vars=new IdentityHashMap<>();
  final Map<ExecutableElement,Map<String,Object>> accessors=new HashMap<>();
  int depth,controlCount;
  boolean roleControl;
  final Set<Element> mutableVars=Collections.newSetFromMap(new IdentityHashMap<>());
  final Set<Element> indexVars=Collections.newSetFromMap(new IdentityHashMap<>());
  boolean hasEnhancedFor(MethodTree m){
    return Boolean.TRUE.equals(new TreeScanner<Boolean,Void>(){
      @Override public Boolean visitEnhancedForLoop(EnhancedForLoopTree q,Void v){return true;}
      @Override public Boolean visitForLoop(ForLoopTree q,Void v){return true;}
      @Override public Boolean visitWhileLoop(WhileLoopTree q,Void v){return true;}
      @Override public Boolean visitIf(IfTree q,Void v){return true;}
      @Override public Boolean visitConditionalExpression(ConditionalExpressionTree q,Void v){return true;}
      @Override public Boolean reduce(Boolean a,Boolean b){return Boolean.TRUE.equals(a)||Boolean.TRUE.equals(b);}
    }.scan(m.getBody(),null));
  }
  BindJavaRecordProjectAst(Trees t,Types ty,Elements el,CompilationUnitTree u,TypeElement o){trees=t;types=ty;elements=el;unit=u;owner=o;positions=t.getSourcePositions();}
  TreePath child(TreePath p,Tree x){return new TreePath(p,x);}
  Element el(TreePath p){Element e=trees.getElement(p);need(e!=null,"E_AST","actual compiler element required");return e;}
  TypeMirror tm(TreePath p){TypeMirror t=trees.getTypeMirror(p);need(t!=null,"E_AST","actual type required");return t;}
  String q(TypeElement t){return t.getQualifiedName().toString();}
  String binary(TypeElement t){return elements.getBinaryName(t).toString();}
  boolean exactMods(ModifiersTree m,Set<Modifier> f){return m.getAnnotations().isEmpty()&&m.getFlags().equals(f);}
  Object type(TypeMirror t){
    return switch(t.getKind()){
      case LONG -> "i64";case BOOLEAN -> "bool";
      case DECLARED -> {
        DeclaredType dt=(DeclaredType)t;TypeElement e=(TypeElement)dt.asElement();
        if(records.containsKey(e)&&dt.getTypeArguments().isEmpty())yield obj("java_record",records.get(e));
        if(q(e).equals("java.util.List")&&dt.getTypeArguments().size()==1){
          Object a=type(dt.getTypeArguments().get(0));need(a instanceof Map<?,?> m&&m.containsKey("java_record"),"E_JAVA_TYPE","immutable list of exact known record only");yield obj("list",a);
        }
        throw new Refuse("E_JAVA_TYPE","unsupported declared value "+t);
      }
      default -> throw new Refuse("E_JAVA_TYPE","unsupported Java value type "+t);
    };
  }
  String desc(TypeMirror t){
    return switch(t.getKind()){
      case LONG -> "J";case BOOLEAN -> "Z";case INT -> "I";case VOID -> "V";
      case DECLARED -> "L"+binary((TypeElement)((DeclaredType)types.erasure(t)).asElement()).replace('.','/')+";";
      default -> throw new Refuse("E_JAVA_TYPE","unsupported exact JVM descriptor");
    };
  }
  String descriptor(ExecutableElement e){
    StringBuilder b=new StringBuilder("(");for(VariableElement p:e.getParameters())b.append(desc(p.asType()));return b.append(")").append(desc(e.getReturnType())).toString();
  }
  Map<String,Object> symbol(ExecutableElement e){
    return obj("owner",binary((TypeElement)e.getEnclosingElement()),"name",e.getSimpleName().toString(),"descriptor",descriptor(e),"params",e.getParameters().stream().map(p->type(p.asType())).toList(),"returns",type(e.getReturnType()));
  }
  List<Object> args(TreePath p,List<? extends ExpressionTree> xs){List<Object> out=new ArrayList<>();for(ExpressionTree x:xs)out.add(expr(child(p,x)));return out;}
  Object indexValue(TreePath p,boolean literal){
    Tree t=p.getLeaf();
    if(t instanceof ParenthesizedTree x)return indexValue(child(p,x.getExpression()),literal);
    if(literal&&t instanceof LiteralTree x&&x.getValue() instanceof Integer v&&v>=0)return obj("op","const","type","i64","value",v);
    need(t instanceof IdentifierTree&&tm(p).getKind()==TypeKind.INT&&indexVars.contains(el(p))&&vars.containsKey(el(p)),"E_JAVA_SCOPE","exact proved indexed-for int local only");
    return obj("op","ref","type","i64","id",vars.get(el(p)));
  }
  TreePath listSizeReceiver(TreePath p){
    need(p.getLeaf() instanceof MethodInvocationTree,"E_JAVA_SCOPE","exact immutable List.size invocation");
    MethodInvocationTree x=(MethodInvocationTree)p.getLeaf();
    need(x.getMethodSelect() instanceof MemberSelectTree&&x.getArguments().isEmpty()&&x.getTypeArguments().isEmpty(),"E_JAVA_SCOPE","explicit List.size receiver");
    TreePath sp=child(p,x.getMethodSelect());Element e=el(sp);need(e instanceof ExecutableElement,"E_JAVA_ID","exact List.size symbol");
    ExecutableElement m=(ExecutableElement)e;
    need(q((TypeElement)m.getEnclosingElement()).equals("java.util.List")&&m.getSimpleName().contentEquals("size")&&descriptor(m).equals("()I")&&tm(p).getKind()==TypeKind.INT,"E_JAVA_TYPE","actual JDK List.size()I");
    TreePath rp=child(sp,((MemberSelectTree)x.getMethodSelect()).getExpression());Object r=type(tm(rp));need(r instanceof Map<?,?> a&&a.containsKey("list"),"E_JAVA_TYPE","exact known nominal immutable list");return rp;
  }
  Object expr(TreePath p){
    need(++depth<=80,"E_RESOURCE","bounded expression");try{
      Tree t=p.getLeaf();
      if(t instanceof ParenthesizedTree x)return expr(child(p,x.getExpression()));
      if(t instanceof LiteralTree x){Object v=x.getValue();need(v instanceof Long||v instanceof Boolean,"E_JAVA_TYPE","long/bool literal only; null and implicit numeric conversion forbidden");return obj("op","const","type",type(tm(p)),"value",v);}
      if(t instanceof IdentifierTree){Element e=el(p);need(vars.containsKey(e),"E_JAVA_ID","exact current immutable local or parameter");return obj("op","ref","type",type(tm(p)),"id",vars.get(e));}
      if(t instanceof TypeCastTree x&&tm(p).getKind()==TypeKind.LONG&&tm(child(p,x.getExpression())).getKind()==TypeKind.INT){
        TreePath xp=child(p,x.getExpression());
        while(xp.getLeaf() instanceof ParenthesizedTree y)xp=child(xp,y.getExpression());
        if(xp.getLeaf() instanceof MethodInvocationTree)return obj("op","list_size","type","i64","actual_jdk_owner","java.util.List","descriptor","()I","receiver",expr(listSizeReceiver(xp)));
        return indexValue(xp,false);
      }
      if(roleControl&&t instanceof BinaryTree x&&(t.getKind()==Tree.Kind.LESS_THAN||t.getKind()==Tree.Kind.EQUAL_TO)){
        TreePath l=child(p,x.getLeftOperand()),r=child(p,x.getRightOperand());
        need(tm(p).getKind()==TypeKind.BOOLEAN,"E_JAVA_TYPE","exact bool comparison result");
        if(tm(l).getKind()==TypeKind.INT&&tm(r).getKind()==TypeKind.INT){
          need((l.getLeaf() instanceof IdentifierTree&&indexVars.contains(el(l)))||(r.getLeaf() instanceof IdentifierTree&&indexVars.contains(el(r))),"E_JAVA_TYPE","only proved indexed-for int comparison");
          return obj("op","checked_compare","name",t.getKind()==Tree.Kind.LESS_THAN?"lt":"eq","type","bool","args",List.of(indexValue(l,true),indexValue(r,true)));
        }
        need(tm(l).getKind()==TypeKind.LONG&&tm(r).getKind()==TypeKind.LONG,"E_JAVA_TYPE","only exact long value comparison; no reference/bool coercion");
        return obj("op","checked_compare","name",t.getKind()==Tree.Kind.LESS_THAN?"lt":"eq","type","bool","args",List.of(expr(l),expr(r)));
      }
      if(t instanceof NewClassTree x){
        need(x.getEnclosingExpression()==null&&x.getClassBody()==null&&x.getTypeArguments().isEmpty(),"E_JAVA_SCOPE","plain actual generated record constructor only");
        Element e=el(p);need(e instanceof ExecutableElement,"E_JAVA_ID","record constructor element required");ExecutableElement ctor=(ExecutableElement)e;TypeElement r=(TypeElement)ctor.getEnclosingElement();
        need(records.containsKey(r)&&ctor.getKind()==ElementKind.CONSTRUCTOR&&elements.getOrigin(ctor)==Elements.Origin.MANDATED,"E_JAVA_SCOPE","compiler-generated canonical record constructor only");
        List<? extends RecordComponentElement> fs=r.getRecordComponents();need(fs.size()==x.getArguments().size()&&fs.size()==ctor.getParameters().size(),"E_JAVA_TYPE","exact canonical constructor fields");
        for(int i=0;i<fs.size();i++)need(types.isSameType(fs.get(i).asType(),ctor.getParameters().get(i).asType())&&types.isSameType(fs.get(i).asType(),tm(child(p,x.getArguments().get(i)))),"E_JAVA_TYPE","exact field argument type; no implicit coercion");
        return obj("op","make_record","type",type(tm(p)),"record",records.get(r),"descriptor",descriptor(ctor),"args",args(p,x.getArguments()));
      }
      if(t instanceof MethodInvocationTree x){
        TreePath sp=child(p,x.getMethodSelect());Element e=el(sp);need(e instanceof ExecutableElement&&x.getTypeArguments().isEmpty(),"E_JAVA_SCOPE","exact attributed invocation");ExecutableElement m=(ExecutableElement)e;String cls=q((TypeElement)m.getEnclosingElement()),n=m.getSimpleName().toString();List<? extends ExpressionTree> as=x.getArguments();
        if(accessors.containsKey(m)){
          need(x.getMethodSelect() instanceof MemberSelectTree&&as.isEmpty(),"E_JAVA_SCOPE","exact record receiver access");var ms=(MemberSelectTree)x.getMethodSelect();return obj("op","get_record","type",type(tm(p)),"field",accessors.get(m),"receiver",expr(child(sp,ms.getExpression())));
        }
        if(methods.containsKey(m)){
          if(x.getMethodSelect() instanceof MemberSelectTree ms)need(el(child(sp,ms.getExpression())).equals(m.getEnclosingElement()),"E_JAVA_SCOPE","own exact static owner only");
          need(as.size()==m.getParameters().size(),"E_JAVA_TYPE","exact static arity");for(int i=0;i<as.size();i++)need(types.isSameType(tm(child(p,as.get(i))),m.getParameters().get(i).asType()),"E_JAVA_TYPE","no implicit argument conversions");
          return obj("op","call","type",type(tm(p)),"selected",methods.get(m),"args",args(p,as));
        }
        if(cls.equals("java.lang.Math")&&Set.of("addExact","subtractExact","multiplyExact").contains(n)&&descriptor(m).equals("(JJ)J")){
          need(x.getMethodSelect() instanceof MemberSelectTree&&el(child(sp,((MemberSelectTree)x.getMethodSelect()).getExpression())).equals(m.getEnclosingElement())&&as.size()==2&&as.stream().allMatch(z->tm(child(p,z)).getKind()==TypeKind.LONG),"E_JAVA_TYPE","exact checked Math long overload");
          return obj("op","checked_math","type","i64","name",n,"descriptor",descriptor(m),"args",args(p,as));
        }
        if(cls.equals("java.util.List")&&n.equals("of")){
          need(x.getMethodSelect() instanceof MemberSelectTree&&el(child(sp,((MemberSelectTree)x.getMethodSelect()).getExpression())).equals(m.getEnclosingElement())&&!m.isVarArgs()&&as.size()>=1&&as.size()<=10,"E_JAVA_SCOPE","actual fixed-arity immutable JDK List.of overload only");
          Object out=type(tm(p));for(ExpressionTree z:as)need(type(tm(child(p,z))).equals(((Map<?,?>)out).get("list")),"E_JAVA_TYPE","homogeneous non-null exact record values");
          String erased=types.erasure(m.asType()).toString();return obj("op","list","type",out,"actual_jdk_owner",binary((TypeElement)m.getEnclosingElement()),"actual_jdk_erased_method",erased,"actual_arity",as.size(),"items",args(p,as));
        }
        if(cls.equals("java.util.List")&&n.equals("get")){
          need(x.getMethodSelect() instanceof MemberSelectTree&&as.size()==1&&m.getParameters().get(0).asType().getKind()==TypeKind.INT,"E_JAVA_SCOPE","exact JDK List.get(int)");
          var ms=(MemberSelectTree)x.getMethodSelect();Object recv=expr(child(sp,ms.getExpression()));
          if(as.get(0) instanceof LiteralTree z&&z.getValue() instanceof Integer index){
            need(index>=0,"E_JAVA_SCOPE","nonnegative literal index");return obj("op","list_get","type",type(tm(p)),"actual_jdk_owner",binary((TypeElement)m.getEnclosingElement()),"actual_index_type","int","receiver",recv,"index",index);
          }
          String erased="("+desc(types.erasure(m.getParameters().get(0).asType()))+")"+desc(types.erasure(m.getReturnType()));need(erased.equals("(I)Ljava/lang/Object;"),"E_JAVA_TYPE","exact erased JDK List.get descriptor");
          return obj("op","list_get","type",type(tm(p)),"actual_jdk_owner",binary((TypeElement)m.getEnclosingElement()),"actual_index_type","int","actual_erased_descriptor",erased,"receiver",recv,"index_expr",indexValue(child(p,as.get(0)),false));
        }
        throw new Refuse("E_JAVA_SCOPE","unknown or non-immutable Java call "+cls+"."+n);
      }
      throw new Refuse("E_JAVA_SCOPE","unadmitted official AST expression "+t.getKind()+" (ordinary long arithmetic wraps; use exact Math methods)");
    }finally{depth--;}
  }
  void discover(ClassTree clazz,TreePath cp){
    owner=(TypeElement)el(cp);unit=cp.getCompilationUnit();need(!owners.containsKey(owner),"E_JAVA_ID","unique top-level source owner");owners.put(owner,cp);
    need(exactMods(clazz.getModifiers(),Set.of(Modifier.PUBLIC,Modifier.FINAL))&&clazz.getExtendsClause()==null&&clazz.getImplementsClause().isEmpty()&&clazz.getTypeParameters().isEmpty(),"E_JAVA_SCOPE","one public final ordinary owner");
    List<MethodTree> ms=new ArrayList<>();
    for(Tree z:clazz.getMembers()){
      TreePath p=child(cp,z);Element e=el(p);
      if(z instanceof ClassTree ct&&z.getKind()==Tree.Kind.RECORD){
        TypeElement r=(TypeElement)e;need(exactMods(ct.getModifiers(),Set.of(Modifier.PUBLIC))&&ct.getImplementsClause().isEmpty()&&ct.getTypeParameters().isEmpty(),"E_JAVA_SCOPE","only plain immutable nested public record");need(!records.containsKey(r),"E_JAVA_ID","distinct actual record declarations");records.put(r,binary(r));
      }else if(z instanceof MethodTree mt){
        if(positions.getEndPosition(unit,z)<0&&elements.getOrigin(e)==Elements.Origin.MANDATED&&e.getKind()==ElementKind.CONSTRUCTOR)continue;
        need(exactMods(mt.getModifiers(),Set.of(Modifier.PUBLIC,Modifier.STATIC))&&mt.getBody()!=null&&mt.getTypeParameters().isEmpty()&&mt.getThrows().isEmpty(),"E_JAVA_SCOPE","ordinary public static closed method only");ms.add(mt);
      }else throw new Refuse("E_JAVA_SCOPE","unknown owner member "+z.getKind());
    }
    allMethods.put(owner,ms);
  }
  void discoverRecords(ClassTree clazz,TreePath cp,List<Map<String,Object>> rs){
    owner=(TypeElement)el(cp);unit=cp.getCompilationUnit();
    for(Tree z:clazz.getMembers())if(z instanceof ClassTree ct&&z.getKind()==Tree.Kind.RECORD){
      TreePath p=child(cp,z);TypeElement r=(TypeElement)el(p);List<Map<String,Object>> fs=new ArrayList<>();
      for(RecordComponentElement f:r.getRecordComponents()){
        need(f.getAnnotationMirrors().isEmpty(),"E_JAVA_SCOPE","no custom record component annotation");String name=ident(f.getSimpleName().toString());ExecutableElement acc=f.getAccessor();Map<String,Object> row=obj("owner",binary(r),"name",name,"type",type(f.asType()),"accessor_descriptor",descriptor(acc));fs.add(row);accessors.put(acc,row);
      }
      need(!fs.isEmpty()&&fs.size()<=32,"E_RESOURCE","bounded nonempty record components");
      Set<String> names=new HashSet<>();for(var f:fs)names.add((String)f.get("name"));
      for(Tree m:ct.getMembers()){
        Element e=el(child(p,m));if(m instanceof MethodTree&&positions.getEndPosition(unit,m)<0&&elements.getOrigin(e)==Elements.Origin.MANDATED&&e.getKind()==ElementKind.CONSTRUCTOR)continue;
        need(m instanceof VariableTree&&names.contains(e.getSimpleName().toString())&&((VariableTree)m).getInitializer()==null&&e.getKind()==ElementKind.FIELD,"E_JAVA_SCOPE","no custom record constructor/accessor/method/initializer");
      }
      rs.add(obj("binary_name",binary(r),"display_name",ident(r.getSimpleName().toString()),"fields",fs));
    }
  }
  void discoverSignatures(TreePath cp){
    owner=(TypeElement)el(cp);unit=cp.getCompilationUnit();
    for(MethodTree m:allMethods.get(owner)){ExecutableElement e=(ExecutableElement)el(child(cp,m));methods.put(e,symbol(e));}
  }
  // Only final explicit return ternaries of exact scalar type; arms stay lazy.
  TreePath unparen(TreePath p){
    while(p.getLeaf() instanceof ParenthesizedTree q)p=child(p,q.getExpression());
    return p;
  }
  Map<String,Object> conditionalReturn(TreePath raw,TypeMirror target,int nesting){
    TreePath p=unparen(raw);
    need(nesting<=12&&types.isSameType(tm(p),target),"E_JAVA_TYPE","exact scalar return arm type; no conditional widening");
    if(p.getLeaf() instanceof ConditionalExpressionTree q){
      need(target.getKind()==TypeKind.LONG||target.getKind()==TypeKind.BOOLEAN,"E_JAVA_TYPE","exact checked scalar conditional return");
      TreePath c=child(p,q.getCondition());need(tm(c).getKind()==TypeKind.BOOLEAN,"E_JAVA_TYPE","exact conditional bool");
      return obj("op","conditional_return","cond",expr(c),"yes",conditionalReturn(child(p,q.getTrueExpression()),target,nesting+1),"no",conditionalReturn(child(p,q.getFalseExpression()),target,nesting+1));
    }
    return obj("op","end","value",expr(p));
  }
  List<Object> controlBlock(TreePath bp,ExecutableElement method,List<Map<String,Object>> locals,Set<String> names,int nesting){
    need(bp.getLeaf() instanceof BlockTree&&nesting<=16,"E_JAVA_SCOPE","explicit bounded compound source block");
    var saved=new IdentityHashMap<Element,String>(vars);var savedMut=new HashSet<Element>(mutableVars);var savedIndex=new HashSet<Element>(indexVars);var out=new ArrayList<Object>();
    try{
      for(StatementTree q:((BlockTree)bp.getLeaf()).getStatements()){
        need(++controlCount<=512,"E_RESOURCE","bounded attributed control statements");TreePath qp=child(bp,q);
        if(q instanceof VariableTree v){
          Element ve=el(qp);Object t=type(ve.asType());boolean fin=exactMods(v.getModifiers(),Set.of(Modifier.FINAL)),plain=exactMods(v.getModifiers(),Set.of());boolean mut=plain&&(t.equals("i64")||t.equals("bool"));
          need((fin||plain)&&v.getInitializer()!=null&&types.isSameType(tm(child(qp,v.getInitializer())),ve.asType()),"E_JAVA_TYPE","exact initialized scalar or immutable-value local; record/list rebind is not admitted");
          String n=ident(v.getName().toString());need(!vars.containsKey(ve),"E_JAVA_ID","unique actual lexical declaration");
          String id="l"+locals.size();Object x=expr(child(qp,v.getInitializer()));vars.put(ve,id);if(mut)mutableVars.add(ve);
          locals.add(obj("id",id,"name",n,"type",t,"mutable",mut,"source_final",fin));out.add(obj("op","bind","target",id,"value",x));continue;
        }
        if(q instanceof ExpressionStatementTree stmt&&stmt.getExpression() instanceof AssignmentTree eq){
          TreePath ep=child(qp,eq);need(eq.getVariable() instanceof IdentifierTree,"E_JAVA_SCOPE","assignment only to exact scalar local, not field/list/alias");Element ve=el(child(ep,eq.getVariable()));
          need(vars.containsKey(ve)&&mutableVars.contains(ve)&&types.isSameType(tm(child(ep,eq.getExpression())),ve.asType()),"E_JAVA_SCOPE","exact current mutable automatic scalar local required");
          out.add(obj("op","rebind","target",vars.get(ve),"value",expr(child(ep,eq.getExpression()))));continue;
        }
        if(q instanceof IfTree it){
          need(it.getThenStatement() instanceof BlockTree&&(it.getElseStatement()==null||it.getElseStatement() instanceof BlockTree)&&tm(child(qp,it.getCondition())).getKind()==TypeKind.BOOLEAN,"E_JAVA_SCOPE","explicit compound if/else and exact bool condition");
          var cond=expr(child(qp,it.getCondition()));var yes=controlBlock(child(qp,it.getThenStatement()),method,locals,names,nesting+1);var no=it.getElseStatement()==null?new ArrayList<Object>():controlBlock(child(qp,it.getElseStatement()),method,locals,names,nesting+1);
          need(!yes.isEmpty()&&(it.getElseStatement()==null||!no.isEmpty()),"E_JAVA_SCOPE","nonempty selected conditional blocks");out.add(obj("op","if","cond",cond,"body",yes,"else",no));continue;
        }
        if(q instanceof WhileLoopTree loop){
          need(loop.getStatement() instanceof BlockTree&&tm(child(qp,loop.getCondition())).getKind()==TypeKind.BOOLEAN,"E_JAVA_SCOPE","explicit compound while and exact bool condition");
          Object cond=expr(child(qp,loop.getCondition()));
          var body=controlBlock(child(qp,loop.getStatement()),method,locals,names,nesting+1);
          need(!body.isEmpty(),"E_JAVA_SCOPE","nonempty compound while body");
          out.add(obj("op","while","cond",cond,"body",body));continue;
        }
        if(q instanceof ForLoopTree loop){
          need(loop.getStatement() instanceof BlockTree&&loop.getInitializer().size()==1&&loop.getInitializer().get(0) instanceof VariableTree&&loop.getCondition() instanceof BinaryTree&&loop.getUpdate().size()==1,"E_JAVA_SCOPE","explicit closed indexed List for-loop");
          VariableTree v=(VariableTree)loop.getInitializer().get(0);TreePath vp=child(qp,v);Element ve=el(vp);
          need(exactMods(v.getModifiers(),Set.of())&&ve.asType().getKind()==TypeKind.INT&&v.getInitializer() instanceof LiteralTree zero&&zero.getValue() instanceof Integer value&&value==0&&!vars.containsKey(ve),"E_JAVA_SCOPE","actual fresh int index initialized to zero");
          BinaryTree cond=(BinaryTree)loop.getCondition();TreePath cp=child(qp,cond);
          need(cond.getKind()==Tree.Kind.LESS_THAN&&cond.getLeftOperand() instanceof IdentifierTree&&el(child(cp,cond.getLeftOperand())).equals(ve),"E_JAVA_SCOPE","exact index < immutable List.size()");
          TreePath rp=listSizeReceiver(child(cp,cond.getRightOperand()));need(rp.getLeaf() instanceof IdentifierTree&&vars.containsKey(el(rp)),"E_JAVA_SCOPE","immutable exact List local or parameter receiver");
          ExpressionStatementTree update=loop.getUpdate().get(0);TreePath up=child(qp,update);need(update.getExpression() instanceof UnaryTree,"E_JAVA_SCOPE","exact unit index increment");
          UnaryTree inc=(UnaryTree)update.getExpression();TreePath ip=child(up,inc);
          need((inc.getKind()==Tree.Kind.POSTFIX_INCREMENT||inc.getKind()==Tree.Kind.PREFIX_INCREMENT)&&inc.getExpression() instanceof IdentifierTree&&el(child(ip,inc.getExpression())).equals(ve),"E_JAVA_SCOPE","exact unit increment of same attributed int index");
          Object source=expr(rp);String id="l"+locals.size();vars.put(ve,id);indexVars.add(ve);
          locals.add(obj("id",id,"name",ident(v.getName().toString()),"type","i64","mutable",false,"index_item",true));
          var body=controlBlock(child(qp,loop.getStatement()),method,locals,names,nesting+1);need(!body.isEmpty(),"E_JAVA_SCOPE","nonempty indexed body");vars.remove(ve);indexVars.remove(ve);
          out.add(obj("op","indexed_for","target",id,"source",source,"body",body));continue;
        }
        if(q instanceof EnhancedForLoopTree loop){
          need(loop.getStatement() instanceof BlockTree,"E_JAVA_SCOPE","explicit compound enhanced-for body");
          TreePath vp=child(qp,loop.getVariable()),ip=child(qp,loop.getExpression());VariableTree v=loop.getVariable();Element ve=el(vp);
          boolean fin=exactMods(v.getModifiers(),Set.of(Modifier.FINAL));need(fin||exactMods(v.getModifiers(),Set.of()),"E_JAVA_SCOPE","plain value loop item");
          Object t=type(tm(ip)),et=type(ve.asType());
          need(t instanceof Map<?,?> a&&a.containsKey("list")&&a.get("list").equals(et)&&et instanceof Map<?,?> r&&r.containsKey("java_record")&&v.getInitializer()==null,"E_JAVA_TYPE","exact official immutable JDK List of nominal record element, no arbitrary iterable");
          String n=ident(v.getName().toString());need(!vars.containsKey(ve),"E_JAVA_ID","unique actual lexical iteration declaration");
          Object source=expr(ip);String id="l"+locals.size();vars.put(ve,id);
          locals.add(obj("id",id,"name",n,"type",et,"mutable",false,"loop_item",true,"loop_item_final",fin));
          var body=controlBlock(child(qp,loop.getStatement()),method,locals,names,nesting+1);need(!body.isEmpty(),"E_JAVA_SCOPE","nonempty iteration body");vars.remove(ve);
          out.add(obj("op","enhanced_for","target",id,"source",source,"body",body));continue;
        }
        if(q instanceof ReturnTree ret){need(ret.getExpression()!=null&&types.isSameType(tm(child(qp,ret.getExpression())),method.getReturnType()),"E_JAVA_TYPE","exact explicit return value");TreePath rp=child(qp,ret.getExpression());if(unparen(rp).getLeaf() instanceof ConditionalExpressionTree){need(nesting==0&&q==((BlockTree)bp.getLeaf()).getStatements().getLast(),"E_JAVA_SCOPE","only final method conditional return");out.add(conditionalReturn(rp,method.getReturnType(),0));}else out.add(obj("op","end","value",expr(rp)));continue;}
        throw new Refuse("E_JAVA_SCOPE","unsupported actual enhanced-for control statement "+q.getKind());
      }
      return out;
    }finally{vars.clear();vars.putAll(saved);mutableVars.clear();mutableVars.addAll(savedMut);indexVars.clear();indexVars.addAll(savedIndex);}
  }
  Map<String,Object> bodies(TreePath cp,String relative){
    owner=(TypeElement)el(cp);unit=cp.getCompilationUnit();ClassTree clazz=(ClassTree)cp.getLeaf();
    List<Map<String,Object>> out=new ArrayList<>();
    for(MethodTree m:allMethods.get(owner)){
      TreePath p=child(cp,m);ExecutableElement e=(ExecutableElement)el(p);vars.clear();mutableVars.clear();indexVars.clear();controlCount=0;List<Map<String,Object>> ports=new ArrayList<>(),locals=new ArrayList<>();Set<String> names=new HashSet<>();List<Object> body=new ArrayList<>();
      for(int i=0;i<m.getParameters().size();i++){
        VariableTree v=m.getParameters().get(i);Element ep=el(child(p,v));need(ep.equals(e.getParameters().get(i))&&exactMods(v.getModifiers(),Set.of()),"E_JAVA_ID","exact ordinary parameter");String n=ident(v.getName().toString());need(names.add(n),"E_JAVA_ID","unique local label");String id="p"+i;vars.put(ep,id);ports.add(obj("id",id,"position",i,"name",n,"type",type(ep.asType())));
      }
      TreePath bp=child(p,m.getBody());List<? extends StatementTree> st=m.getBody().getStatements();need(!st.isEmpty()&&st.size()<=80,"E_RESOURCE","bounded body statements");
      if(roleControl){
        need(st.get(st.size()-1) instanceof ReturnTree,"E_JAVA_SCOPE","explicit final return required");
        body=controlBlock(bp,e,locals,names,0);
      }else for(int i=0;i<st.size();i++){
        StatementTree q=st.get(i);TreePath qp=child(bp,q);
        if(i==st.size()-1){need(q instanceof ReturnTree&&((ReturnTree)q).getExpression()!=null,"E_JAVA_SCOPE","one final return");ExpressionTree v=((ReturnTree)q).getExpression();need(types.isSameType(tm(child(qp,v)),e.getReturnType()),"E_JAVA_TYPE","exact return type");body.add(obj("op","end","value",expr(child(qp,v))));}
        else{
          need(q instanceof VariableTree,"E_JAVA_SCOPE","ordered immutable local declaration only");VariableTree v=(VariableTree)q;Element ve=el(qp);need(exactMods(v.getModifiers(),Set.of(Modifier.FINAL))&&v.getInitializer()!=null&&types.isSameType(tm(child(qp,v.getInitializer())),ve.asType()),"E_JAVA_TYPE","explicit final exact value local");String n=ident(v.getName().toString());need(names.add(n),"E_JAVA_ID","unique local name");String id="l"+locals.size();Object x=expr(child(qp,v.getInitializer()));vars.put(ve,id);locals.add(obj("id",id,"name",n,"type",type(ve.asType())));body.add(obj("op","bind","target",id,"value",x));
        }
      }
      out.add(obj("symbol",methods.get(e),"ports",ports,"locals",locals,"body",body));
    }
    return obj("owner",binary(owner),"package",unit.getPackageName()==null?"":unit.getPackageName().toString(),"class",ident(clazz.getSimpleName().toString()),"relative",relative,"methods",out);
  }
  void approvedImports(TreePath cp){
    unit=cp.getCompilationUnit();
    for(ImportTree it:unit.getImports()){
      need(!it.isStatic(),"E_JAVA_SCOPE","no static import");
      TreePath ip=TreePath.getPath(unit,it), q=child(ip,it.getQualifiedIdentifier());Element e=trees.getElement(q);
      need(e instanceof TypeElement,"E_JAVA_SCOPE","explicit import must resolve to exact known type, no wildcard");
      TypeElement te=(TypeElement)e;need(owners.containsKey(te)||records.containsKey(te)||this.q(te).equals("java.util.List"),"E_JAVA_SCOPE","import outside reviewed source/JDK List scope");
    }
  }
  static Map<String,Object> extract(List<Path> src,Path base,Path empty)throws IOException{
    JavaCompiler c=ToolProvider.getSystemJavaCompiler();need(c!=null,"E_ENGINE","official javac absent");DiagnosticCollector<JavaFileObject> ds=new DiagnosticCollector<>();
    try(StandardJavaFileManager fm=c.getStandardFileManager(ds,Locale.ROOT,StandardCharsets.UTF_8)){
      JavacTask task=(JavacTask)c.getTask(null,fm,ds,List.of("-proc:none","-source","21","-target","21","-classpath",empty.toString(),"-sourcepath",empty.toString()),null,fm.getJavaFileObjectsFromPaths(src));
      ArrayList<CompilationUnitTree> units=new ArrayList<>();task.parse().forEach(units::add);task.analyze();for(var d:ds.getDiagnostics())if(d.getKind()==Diagnostic.Kind.ERROR)throw new Refuse("E_JAVA_CHECK",d.getCode()+": "+d.getMessage(Locale.ROOT));
      need(units.size()==src.size()&&units.size()>=1&&units.size()<=16,"E_JAVA_SCOPE","exact bounded supplied source closure");
      var trees=Trees.instance(task);
      List<TreePath> paths=new ArrayList<>();Map<TreePath,String> rel=new LinkedHashMap<>();
      for(var u:units){
        need(u.getPackageAnnotations().isEmpty()&&u.getTypeDecls().size()==1&&u.getTypeDecls().get(0).getKind()==Tree.Kind.CLASS,"E_JAVA_SCOPE","one exact top-level public final owner per source file");
        Path actual=Path.of(u.getSourceFile().toUri()).toAbsolutePath().normalize();need(actual.startsWith(base)&&src.contains(actual),"E_PIN","actual compiler source unit must be in exact reviewed closure");
        var p=TreePath.getPath(u,u.getTypeDecls().get(0));paths.add(p);rel.put(p,base.relativize(actual).toString().replace('\\','/'));
      }
      var first=paths.get(0);var processor=new BindJavaRecordProjectAst(trees,task.getTypes(),task.getElements(),first.getCompilationUnit(),(TypeElement)trees.getElement(first));
      for(var p:paths)processor.discover((ClassTree)p.getLeaf(),p);
      for(var p:paths)processor.approvedImports(p);
      var rs=new ArrayList<Map<String,Object>>();for(var p:paths)processor.discoverRecords((ClassTree)p.getLeaf(),p,rs);
      for(var p:paths)processor.discoverSignatures(p);
      need(!processor.records.isEmpty()&&processor.records.size()<=64&&!processor.methods.isEmpty()&&processor.methods.size()<=128,"E_RESOURCE","bounded closed record+method project");
      processor.roleControl=processor.allMethods.values().stream().flatMap(Collection::stream).anyMatch(processor::hasEnhancedFor);
      var us=new ArrayList<Map<String,Object>>();for(var p:paths)us.add(processor.bodies(p,rel.get(p)));
      var result=obj("schema","javac-immutable-record-project-ast-v1","records",rs,"units",us);
      if(processor.roleControl)result.put("role_control",true);return result;
    }
  }
  public static void main(String[] args){try{
    need(args.length>=3&&args.length<=18,"E_INPUT","exact base, empty classpath, supplied source members");
    Path base=Path.of(args[0]).toAbsolutePath().normalize();List<Path> src=new ArrayList<>();
    for(int i=2;i<args.length;i++)src.add(base.resolve(args[i]).normalize());
    System.out.println(json(obj("ok",true,"ast",extract(src,base,Path.of(args[1])))));
  }catch(Refuse e){System.out.println(json(obj("ok",false,"code",e.code,"error",e.getMessage())));System.exit(1);}catch(IOException|RuntimeException e){System.out.println(json(obj("ok",false,"code","E_AST","error",String.valueOf(e.getMessage()))));System.exit(1);}}
}
