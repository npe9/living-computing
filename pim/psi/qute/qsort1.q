% Quick Sort (parallel sort)

qsort(X) <- qsort1(X, R, []); R.

qsort1(L, R, R0) <-
        if #L = [X . L0] then
                partition(L0, X, L1, L2);
                qsort1(L2, R1, #R0), qsort1(L1, #R, [X . R1])
        else
                R = R0.

partition(L, X, L1, L2) <-
        if #L = [X0 . L0] then
                if le(#X0, ##X) then
                        ##L1 = [#X0 . L1];
                        partition(#L0, ##X, L1, ##L2)
                else
                        #L2 = [X0 . L2];
                        partition(L0, #X, #L1, L2)
        else
                L1 = L2 = [].
