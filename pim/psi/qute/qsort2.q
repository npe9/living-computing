% Quick Sort (sequential sort)

qsort(X) <- qsort1(X, []).

qsort1(L, R0) <-
        if #L = [X . L0] then
                (L1, L2) = partition(L0, X);
                qsort1(L1, [X . qsort1(L2, #R0)])
        else
                R0.

partition(L, X) <-
        if #L = [X0 . L0] then
                (L1, L2) = partition(L0, #X);
                if le(#X0, ##X) then
                        ([#X0 . #L1], #L2)
                else
                        (L1, [X0 . L2])
        else
                ([], []).
