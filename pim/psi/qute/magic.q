%MAGIC SERIES

magic_series(X) <-
        magic_series1(X,Y),outstream(Y);().

magic_series1(X,T) <-
        if #X = 1 then
                #T = [1]
        else if even(#X) then
                Z = #X / 2;
                #T = [#X.Tail];
                magic_series1(Z,Tail)
        else
                Z = X @ 3 + 1;
                magic_series1(Z,Tail), T = [X.Tail].

even(X) <-
        if mod(#X,2) = 0 then
                ()
        else
                fail.

outstream L <-
        if #L = [X . L1] then
                write X; nl(); outstream L1
        else if L = * then
                ()
        else
                fail.
