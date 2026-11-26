package ro.getfit.app;

import java.io.FilterInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Single byte-range handling for local MP4 playback and seeking. */
public final class MediaRange {
    public final long start, end, length;
    public final int status;
    private MediaRange(long start, long end, int status) {
        this.start=start; this.end=end; this.length=Math.max(0,end-start+1); this.status=status;
    }
    public static MediaRange parse(String header, long size) {
        if(header==null) return new MediaRange(0,size-1,200);
        Matcher match=Pattern.compile("bytes=(\\d*)-(\\d*)").matcher(header.trim());
        if(size<=0 || !match.matches()) return new MediaRange(0,-1,416);
        try {
            long start,end;
            if(match.group(1).isEmpty()) {
                long suffix=Long.parseLong(match.group(2));
                if(suffix<=0) return new MediaRange(0,-1,416);
                start=Math.max(0,size-suffix); end=size-1;
            } else {
                start=Long.parseLong(match.group(1));
                end=match.group(2).isEmpty()?size-1:Math.min(size-1,Long.parseLong(match.group(2)));
            }
            if(start>=size || end<start) return new MediaRange(0,-1,416);
            return new MediaRange(start,end,206);
        } catch(NumberFormatException error) { return new MediaRange(0,-1,416); }
    }
    public InputStream stream(InputStream input) throws IOException {
        long skipped=0;
        while(skipped<start) {
            long step=input.skip(start-skipped);
            if(step>0) skipped+=step;
            else if(input.read()==-1) {input.close();throw new IOException("Incomplete media asset");}
            else skipped++;
        }
        return new Limited(input,length);
    }
    private static final class Limited extends FilterInputStream {
        private long remaining;
        Limited(InputStream in,long length) {super(in);remaining=length;}
        @Override public int read() throws IOException {
            if(remaining==0) return -1;
            int result=super.read(); if(result>=0)remaining--; return result;
        }
        @Override public int read(byte[] buffer,int off,int len) throws IOException {
            if(len==0)return 0;
            if(remaining==0)return -1;
            int result=in.read(buffer,off,(int)Math.min(len,remaining));
            if(result>0)remaining-=result;return result;
        }
        @Override public long skip(long n) throws IOException {
            long skipped=in.skip(Math.min(Math.max(0,n),remaining));remaining-=skipped;return skipped;
        }
        @Override public int available() throws IOException {return (int)Math.min(in.available(),remaining);}
    }
}
