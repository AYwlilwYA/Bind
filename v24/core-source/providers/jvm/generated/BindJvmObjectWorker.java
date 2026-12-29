import java.io.*;
public final class BindJvmObjectWorker {
    private Object obj;
    private static long number(DataInputStream in,long min,long max)throws IOException {long x=in.readLong();if(x<min||x>max)throw new IOException("domain");return x;}
    private static boolean bool(DataInputStream in)throws IOException{int x=in.readUnsignedByte();if(x>1)throw new IOException("bool");return x!=0;}
    private static byte[] bytes(DataInputStream in,int max)throws IOException {int n=in.readInt();if(n<0||n>max)throw new IOException("bytes bound");byte[] v=new byte[n];in.readFully(v);return v;}
    private static void finish(DataInputStream in)throws IOException{if(in.read()!=-1)throw new IOException("trailing request");}
    private byte[] request(byte[] frame)throws IOException{
        DataInputStream in=new DataInputStream(new ByteArrayInputStream(frame));ByteArrayOutputStream buf=new ByteArrayOutputStream();DataOutputStream out=new DataOutputStream(buf);
        try {int op=in.readInt();switch(op){
case 0: { if(obj!=null) throw new IOException("already opened"); int p0 = (int)number(in,0L,4096L); finish(in); obj=new java.util.BitSet(p0); out.writeByte(0); break; }
case 7: { if(obj!=null) throw new IOException("already opened");  finish(in); obj=new java.util.zip.CRC32(); out.writeByte(0); break; }
case 1: { if(!(obj instanceof java.util.BitSet)) throw new IOException("receiver"); int p0 = (int)number(in,0L,4096L); int p1 = (int)number(in,0L,4096L); finish(in); ((java.util.BitSet)obj).set(p0,p1); out.writeByte(0); break; }
case 2: { if(!(obj instanceof java.util.BitSet)) throw new IOException("receiver"); int p0 = (int)number(in,0L,4095L); finish(in); boolean result=((java.util.BitSet)obj).get(p0); out.writeByte(0); out.writeByte(result?1:0); break; }
case 3: { if(!(obj instanceof java.util.BitSet)) throw new IOException("receiver"); int p0 = (int)number(in,0L,4095L); finish(in); ((java.util.BitSet)obj).flip(p0); out.writeByte(0); break; }
case 4: { if(!(obj instanceof java.util.BitSet)) throw new IOException("receiver");  finish(in); long result=((java.util.BitSet)obj).cardinality(); if(result<0L || result>4096L) throw new IOException("result bounds"); out.writeByte(0); out.writeLong(result); break; }
case 5: { if(!(obj instanceof java.util.BitSet)) throw new IOException("receiver");  finish(in); byte[] result=((java.util.BitSet)obj).toByteArray(); if(result==null || result.length>512) throw new IOException("result bounds"); out.writeByte(0); out.writeInt(result.length); out.write(result); break; }
case 8: { if(!(obj instanceof java.util.zip.CRC32)) throw new IOException("receiver"); byte[] p0 = bytes(in,4096); int p1 = (int)number(in,0L,4096L); int p2 = (int)number(in,0L,4096L); finish(in); ((java.util.zip.CRC32)obj).update(p0,p1,p2); out.writeByte(0); break; }
case 9: { if(!(obj instanceof java.util.zip.CRC32)) throw new IOException("receiver");  finish(in); long result=((java.util.zip.CRC32)obj).getValue(); if(result<0L || result>4294967295L) throw new IOException("result bounds"); out.writeByte(0); out.writeLong(result); break; }
case 10: { if(!(obj instanceof java.util.zip.CRC32)) throw new IOException("receiver");  finish(in); ((java.util.zip.CRC32)obj).reset(); out.writeByte(0); break; }
        default: throw new IOException("unknown operation");
        }} catch(IOException invalid){return new byte[]{1};}
          catch(RuntimeException actual){return new byte[]{4};}
        out.flush();return buf.toByteArray();
    }
    public static void main(String[] args)throws IOException{
        if(!System.getProperty("java.version").equals("21.0.13.1"))throw new IOException("JDK version");
        BindJvmObjectWorker worker=new BindJvmObjectWorker();
        DataInputStream in=new DataInputStream(new BufferedInputStream(System.in));DataOutputStream out=new DataOutputStream(new BufferedOutputStream(System.out));
        for(int calls=0;calls<1024;calls++){ int first=in.read();if(first==-1)return;
            int n=(first<<24)|(in.readUnsignedByte()<<16)|(in.readUnsignedByte()<<8)|in.readUnsignedByte();
            if(n<4||n>33000)throw new IOException("packet length");
            byte[] frame=new byte[n];in.readFully(frame);byte[] reply=worker.request(frame);
            if(reply.length<1||reply.length>4101)throw new IOException("response limit");
            out.writeInt(reply.length);out.write(reply);out.flush();
        }
    }
}
