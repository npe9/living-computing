% Hamming sequence

hamming() <- ham S, outstream S.

ham S <-
        S = [1 . ST];
        smul(S, 2, S2), smul(S, 3, S3), smul(S, 5, S5),
        select(S2, S3, S5, ST).

smul(S, N, MS) <-
        if #S = [X . ST] then
                #MS = [#N@X . MST],
                smul(ST, #N, MST)
        else
                fail.

select(S2, S3, S5, S) <-
        if #S2 = [M2 . S2T], #S3 = [M3 . S3T], #S5 = [M5 . S5T] then
                #S = [Min = min(M2, M3, M5) . ST];
                select(news(Min, M2, S2T),
                       news(Min, M3, S3T),
                       news(Min, M5, S5T),
                       ST)
        else
                fail.

min(X, Y, Z) <- min2(min2(X, Y), Z).

min2(X, Y) <-
        if le(#X, #Y) then
                #X
        else
                Y.

news(Min, M, S) <-
        if lt(#Min, #M) then
                [#M . #S]
        else
                S.

outstream(l) <-
        if #l = [x . L] then
                write(x); nl(); outstream(L)
        else
                fail.
