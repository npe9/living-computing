// Psi3PuShow.bsv -- BENCH ONLY: a word's record (PRes) in the text
// ref/psi3/kl0_bsv.py canon() gives kl0_pu's: "W ..." for a word, "X upc
// #bit ..." where the PU stopped, "L upc" where the flow left the routine.
package Psi3PuShow;

import Vector::*;
import PimKl1Pu::*;
import PimKl1PuShow::*;
import Psi3Types::*;

function Action rdW(RdE e);
  action
    if (e.n == NSR) $write("S%h", e.i); else nameW(e.n, e.i);
    $write("="); pvW(e.v);
  endaction
endfunction

function Action cellW(Maybe#(Tuple2#(Bit#(32), PV)) c);
  action
    if (c matches tagged Valid {.a, .v}) begin $write("%h=", a); pvW(v); end
  endaction
endfunction

function Action showPRes(PRes r);
  action
    if (r.left) $display("L %h", r.upc);
    else if (r.stop != 0) begin
      $write("X %h", r.upc);
      for (Integer i = 0; i < 96; i = i + 1)
        if (r.stop[i] == 1) begin
          $write(" #%0d ", i);
          case (i)
            7: $write("special register read onto S1");
            8: $write("undo with an empty trail buffer");
            9: $write("bench: trail buffer full");
            10: $write("value_to_tag on a value not known");
            11: $write("trap entry");
            default: stopW(fromInteger(i));
          endcase
          $write(";");
        end
      $display("");
    end
    else begin
      $write("W %0d %h r[", r.cycle, r.upc);
      for (Integer i = 0; i < 2; i = i + 1)
        if (r.reads[i] matches tagged Valid .e) begin if (i > 0) $write(" "); rdW(e); end
      $write("] w[");
      Integer order[6] = {1, 2, 4, 5, 6, 7};
      Vector#(6, Bool) wv = newVector;
      for (Integer i = 0; i < 6; i = i + 1) wv[i] = isValid(r.wr[order[i]]);
      for (Integer i = 0; i < 6; i = i + 1)
        if (r.wr[order[i]] matches tagged Valid .x) begin
          if (anyBefore(wv, i)) $write(" ");
          case (order[i]) 1: $write("XR="); 2: $write("YR="); 4: $write("MDR1="); 5: $write("MDR2=");
                          6: $write("MAR1="); default: $write("MAR2="); endcase
          pvW(x);
        end
      $write("] g[");
      for (Integer i = 0; i < 4; i = i + 1)
        if (r.regw[i] matches tagged Valid .e) begin if (i > 0) $write(" "); rdW(e); end
      $write("] mr["); cellW(r.memr); $write("] mw["); cellW(r.memw); $write("] c=");
      case (r.cond) CNone: $write("-"); CFalse: $write("0"); CTrue: $write("1");
                    CPoison: $write("P"); CStale: $write("S"); endcase
      $write(" cc=");
      case (r.cc.k) TNone: $write("-"); TS: $write("S"); TE: $write("%0d", r.cc.cyc); endcase
      $write(" t=");
      case (r.tdar.k) TNone: $write("-"); TS: $write("S/%h", r.tdar.b);
                      TE: $write("%0d/%h", r.tdar.cyc, r.tdar.b); endcase
      if (r.mcf matches tagged Valid .m) $write(" m=%h f[", {2'b0, m}); else $write(" m=- f[");
      if (r.flagw matches tagged Valid {.f, .b}) $write("%0d=%0d", f, b ? 1 : 0);
      $write("] a=");
      if (r.alf.k == ANone) $write("-");
      else begin
        $write("("); pvW(r.alf.a); $write(","); pvW(r.alf.b); $write(",");
        if (r.alf.v.k == KStale) $write("S"); else $write("%h", r.alf.v.v);
        $write(")");
      end
      if (r.push matches tagged Valid .p) $write(" p=%h", p); else $write(" p=-");
      $write(" o=%0d s[", r.pop ? 1 : r.drop ? 2 : 0);
      if (r.sregw matches tagged Valid {.n, .v}) begin $write("%h=", {2'b0, n}); pvW(v); end
      $write("] b=%0d n=", r.trb);
      if (r.next matches tagged Valid .n) $display("%h", n); else $display("-");
    end
  endaction
endfunction

endpackage
