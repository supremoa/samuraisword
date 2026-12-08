from secrets import SystemRandom

TABLE = {3:(1,2,0),4:(2,2,0),5:(2,2,1),6:(2,3,1),7:(3,3,1),8:(3,3,2)}

def deal(players):
    if len(players) not in TABLE or len(set(players)) != len(players):
        raise ValueError('Se necesitan entre 3 y 8 jugadores distintos.')
    rng = SystemRandom()
    roles = [role for role,n in zip(('Samurái','Ninja','Ronin'), TABLE[len(players)]) for _ in range(n)]
    rng.shuffle(roles)
    order = list(players)
    rng.shuffle(order)
    return dict(roles=dict(zip(players,roles)), chain=dict(zip(order,order[1:]+order[:1])), first=rng.choice(players), delivered=[], state='sending')
