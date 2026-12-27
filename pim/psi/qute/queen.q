% **** Eight Queens ****

queen(N) <- S0 = generate(N); try(N,S0,1,S0,[],[],[]).

generate(N) <-
        if #N = 0 then
                []
        else
                [N.generate(N-1)].

try(C,SR,SC,S0,Rs,CpRs,CmRs) <-
        if #C = 0 then
                #Rs
        else if #SR = [] then
                fail
        else
                SR = [R.SR1];
                if try1(#C,#R,#SC,#S0,#Rs,#CpRs,#CmRs) = Q then
                        Q
                else
                        try(C,SR1,SC+1,S0,Rs,CpRs,CmRs).

try1(C,R,SC,S0,Rs,CpRs,CmRs) <-
        CpR = C+R, notmem(CpR,CpRs),
        CmR = C-R, notmem(CmR,CmRs),
        S01 = delete(S0,SC);
        try(C-1,S01,1,S01,[R.Rs],[CpR.CpRs],[CmR.CmRs]).

delete([A.L],K) <-
        if #K = 1 then
                #L
        else
                [A.delete(L,K-1)].

notmem(A,L) <-
        if #L = [] then
                ()
        else
                L = [B.L1];
                if ~(#A = #B) then
                        notmem(#A,#L1)
                else
                        fail.
