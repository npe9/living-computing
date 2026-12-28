% Eratosthenes' sieve

primes() <- integers(2, i), sift(i, j), outstream(j).

integers(x, [x . l]) <- integers(x+1, l).

sift(i, j) <-
        if #i = [p . I] then
                #j = [p . J]; filter(I, p, r), sift(r, J)
        else
                fail.

filter(i, p, r) <-
        if #i = [n . I] then
                if mod(#n, ##p) = 0 then
                        filter(#I, ##p, ##r)
                else
                        #r = [n . R]; filter(I, #p, R)
        else
                fail.

outstream(l) <-
        if #l = [x . L] then
                write(x); nl(); outstream(L)
        else
                fail.
