expand(Fun, Init) <-
        lambda Args.(
                if #Args = * then ##Init
                else (Args = [Fst . Rst];
                      #Fun(Fst, (expand(#Fun, #Init))(Rst))
                )
        ).

Plus = (lambda x, y . (x + y));
Sum = expand(Plus, 0);
Sum [1, 2, 3].

Comp = (lambda f, g. (lambda x. #f(#g x)));
Car = (lambda [x . y]. x);
Cdr = (lambda [x . y]. y);
Compseq = expand(Comp, (lambda x. x));
Caddr = Compseq [Car, Cdr, Cdr];
Caddr [1, 2, 3, 4].
