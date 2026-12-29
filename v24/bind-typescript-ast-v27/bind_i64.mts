// Explicit audited arithmetic contract for TypeScript→Bind bigint profile.
export class BindArithmeticError extends Error {
  readonly code: string;
  constructor(code:string, message:string){super(message); this.code=code;}
}
const MIN=-(1n<<63n), MAX=(1n<<63n)-1n;
export function checked(x:bigint):bigint {
  if(typeof x!=="bigint") throw new BindArithmeticError("E_TYPE","expected bigint/i64");
  if(x<MIN||x>MAX) throw new BindArithmeticError("E_OVERFLOW","i64 overflow");
  return x;
}
export function add(a:bigint,b:bigint):bigint {return checked(checked(a)+checked(b));}
export function sub(a:bigint,b:bigint):bigint {return checked(checked(a)-checked(b));}
export function mul(a:bigint,b:bigint):bigint {return checked(checked(a)*checked(b));}
export function div(a:bigint,b:bigint):bigint { a=checked(a);b=checked(b);if(b===0n)throw new BindArithmeticError("E_DIV_ZERO","division by zero");return checked(a/b); }
export function mod(a:bigint,b:bigint):bigint { a=checked(a);b=checked(b);if(b===0n)throw new BindArithmeticError("E_DIV_ZERO","division by zero");return checked(a%b); }
