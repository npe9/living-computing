% MISSIONARIES AND CANNIBALS

m_c() <-
        Statelist =
        search([["M".3],["C".3],"Boat"],
               [["M".0],["C".0]],
               [[["M".0],["C".2]],
                [["M".1],["C".1]],
                [["M".2],["C".0]],
                [["M".0],["C".1]],
                [["M".1],["C".0]]],
               [[["M".3],["C".3],"Boat"]]);
        revoutstream(Statelist).

% search(leftbank state,rightbank state, move list)

search(Leftbank,Rightbank,Movelist,Statelist) <-
        Allmoves = [[["M".0],["C".2]],
                    [["M".1],["C".1]],
                    [["M".2],["C".0]],
                    [["M".0],["C".1]],
                    [["M".1],["C".0]]];
        if #Leftbank = [["M".0],["C".0]] then #Statelist
        else if #Movelist = * then fail
        else if boatat(#Leftbank) then
                if [Newl.Newr] =
                   move(##Leftbank,##Rightbank,car(##Movelist));
                   newstate(Newl,##Statelist) then
                   search(Newl,Newr,##Allmoves,[Newl.##Statelist])
                else
                   search(#Leftbank,#Rightbank,cdr(#Movelist),
                          #Statelist)
        else if [Newr.Newl] =
                move(#Rightbank,#Leftbank,car(#Movelist)) ;
                newstate(Newl,#Statelist) then
                search(Newl,Newr,#Allmoves,[Newl.#Statelist])
        else search(Leftbank,Rightbank,cdr(Movelist),Statelist).

boatat(Bank) <-
        if #Bank = [X,Y,"Boat"] then ()
        else fail.

move(From,To,Passengers) <-
        [depart(From,Passengers).arrive(To,Passengers)].

depart(Bank,Passengers) <-
        Bank = [["M".Bm],["C".Bc],"Boat"];
        Passengers = [["M".Pm],["C".Pc]];
        Xm = Bm - Pm; Xc = Bc - Pc;
        if lt(#Xm,0) then fail
        else if lt(#Xc,0) then fail
        else if gt(#Xm,0) then
                ge(#Xm,#Xc); [["M".#Xm],["C".#Xc]]
        else [["M".Xm],["C".Xc]].

arrive(Bank,Passengers) <-
        Bank = [["M".Bm],["C".Bc]];
        Passengers = [["M".Pm],["C".Pc]];
        Xm = Bm + Pm; Xc = Bc + Pc;
        if gt(#Xm,0) then
           ge(#Xm,#Xc); [["M".#Xm],["C".#Xc],"Boat"]
        else [["M".Xm],["C".Xc],"Boat"].

newstate(X,Y) <-
        if #Y = * then ()
        else
                Y = [Y1.Yrest];
                if #X = #Y1 then fail
                else newstate(X,Yrest).

car([X.Y]) <- X.

cdr([X.Y]) <- Y.

revoutstream(List) <-
        if #List = * then ()
        else  List = [H.T];revoutstream(T);write(H);nl().
