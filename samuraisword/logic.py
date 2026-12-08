from secrets import SystemRandom

TABLE = {3:(1,2,0),4:(2,2,0),5:(2,2,1),6:(2,3,1),7:(3,3,1),8:(3,3,2)}

def deal(players):
    if len(players) not in TABLE or len(set(players)) != len(players):
        raise ValueError('Se necesitan entre 3 y 8 jugadores distintos.')
    rng = SystemRandom()
    a,b,c = TABLE[len(players)]
    samurai = {1:[3], 2:[1,3], 3:[1,2,3]}[a]
    ninja = rng.sample([1,2,3], b)
    ronin = list(range(1,c+1))
    roles = [f'{role} ' + '⭐' * stars for role, counts in (('Samurái',samurai),('Ninja',ninja),('Ronin',ronin)) for stars in counts]
    rng.shuffle(roles)
    order = list(players)
    rng.shuffle(order)
    return dict(roles=dict(zip(players,roles)), chain=dict(zip(order,order[1:]+order[:1])), first=rng.choice(players), state='active')
