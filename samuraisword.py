import asyncio
import uuid
import discord
from redbot.core import commands, Config
from .logic import TABLE, deal

class Room(discord.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog
        for action,label,style in [
            ('join','Unirse',discord.ButtonStyle.success),('leave','Salir',discord.ButtonStyle.secondary),
            ('start','Iniciar / reintentar',discord.ButtonStyle.primary),('role','Consultar mi rol',discord.ButtonStyle.primary),
            ('finish','Finalizar',discord.ButtonStyle.danger),('repeat','Repetir',discord.ButtonStyle.success),
            ('close','Cerrar / cancelar',discord.ButtonStyle.secondary)]:
            button=discord.ui.Button(label=label,style=style,custom_id='samuraisword:v2:'+action)
            async def callback(interaction, action=action):
                await self.cog.handle(interaction,action)
            button.callback=callback
            self.add_item(button)

class SamuraiSword(commands.Cog):
    def __init__(self, bot):
        self.bot=bot
        self.config=Config.get_conf(self,identifier=837291604152,force_registration=True)
        self.config.register_guild(game=None)
        self.locks={}
        self.view=Room(self)

    async def cog_load(self):
        self.bot.add_view(self.view)

    def cog_unload(self):
        self.view.stop()

    def lock(self,guild):
        return self.locks.setdefault(guild.id,asyncio.Lock())

    def panel(self,g):
        p=g['players']; n=len(p)
        e=discord.Embed(title='⚔️ Samurai Sword — Cadena secreta',description=f"Estado: { {'pending':'Inscripciones','sending':'Envío pendiente','active':'En curso','finished':'Finalizada'}[g['state']]}\nParticipantes ({n}/8): "+(', '.join(f'<@{u}>' for u in p) or 'Ninguno'))
        if n in TABLE:
            a,b,c=TABLE[n]; e.add_field(name='Distribución',value=f'{a} samuráis · {b} ninjas · {c} ronin')
        if g['state'] in ('sending','active'):
            e.add_field(name='Privados enviados',value=f"{len(g['delivered'])}/{n}")
        if g['state']=='active':
            e.add_field(name='Jugador inicial',value=f"<@{g['first']}>")
        if g['state']=='finished':
            e.add_field(name='Identidades',value='\n'.join(f"<@{u}>: {g['roles'][u]} — conocía a <@{g['chain'][u]}>" for u in p),inline=False)
        return e

    async def dm(self,g,uid):
        target=g['chain'][uid]
        user=await self.bot.fetch_user(int(uid))
        other=await self.bot.fetch_user(int(target))
        await user.send(f"⚔️ Samurai Sword — ronda {g['round']}\nTu rol: **{g['roles'][uid]}**\nConoces a **{other.display_name}** (<@{target}>): **{g['roles'][target]}**\nInformación secreta.",allowed_mentions=discord.AllowedMentions.none())

    @commands.hybrid_command(name='samurai')
    @commands.guild_only()
    async def samurai(self,ctx):
        """Abre o recupera la sala de Samurai Sword."""
        async with self.lock(ctx.guild):
            conf=self.config.guild(ctx.guild); g=await conf.game()
            if g and g.get('version')!=2:
                return await ctx.send('Existe una partida de la versión anterior. Finalízala o cancélala antes de actualizar.')
            if g and g['owner']!=str(ctx.author.id):
                return await ctx.send('Ya hay una sala. Pide al organizador que recupere el panel.')
            if not g:
                g=dict(version=2,owner=str(ctx.author.id),players=[str(ctx.author.id)],state='pending')
            msg=await ctx.send(embed=self.panel(g),view=self.view,allowed_mentions=discord.AllowedMentions.none())
            g['message']=str(msg.id); await conf.game.set(g)

    async def handle(self,i,action):
        await i.response.defer(ephemeral=True,thinking=True)
        async def reply(s):
            await i.followup.send(s,ephemeral=True)
        if not i.guild or not i.message:
            return await reply('Solo disponible en un servidor.')
        async with self.lock(i.guild):
            conf=self.config.guild(i.guild); g=await conf.game(); uid=str(i.user.id)
            if not g or g.get('message')!=str(i.message.id):
                return await reply('Este panel ya no está vigente.')
            state=g['state']; p=g['players']
            if action not in ('join','leave','role') and uid!=g['owner']:
                return await reply('Solo el organizador puede hacerlo.')
            if action in ('join','leave'):
                if state!='pending': return await reply('Inscripciones cerradas.')
                if action=='join':
                    if i.user.bot or uid in p or len(p)>=8: return await reply('No puedes unirte: ya inscrito o sala llena.')
                    p.append(uid)
                else:
                    if uid not in p: return await reply('No estás inscrito.')
                    p.remove(uid)
            elif action=='role':
                if state not in ('sending','active') or uid not in p: return await reply('No tienes rol activo.')
                try: await self.dm(g,uid)
                except discord.HTTPException: return await reply('Habilita los mensajes privados del servidor.')
                if uid not in g['delivered']: g['delivered'].append(uid)
            elif action=='start':
                if state not in ('pending','sending'): return await reply('No puedes iniciar ahora.')
                if state=='pending':
                    if len(p) not in TABLE: return await reply('Se necesitan de 3 a 8 participantes.')
                    g.update(deal(p),round=uuid.uuid4().hex[:8]); await conf.game.set(g)
                for player in p:
                    if player in g['delivered']: continue
                    try: await self.dm(g,player)
                    except discord.HTTPException: continue
                    g['delivered'].append(player); await conf.game.set(g)
            elif action=='finish':
                if state!='active': return await reply('No hay partida activa.')
                g['state']='finished'
            elif action=='repeat':
                if state!='finished': return await reply('Finaliza primero la partida.')
                g={k:g[k] for k in ('version','owner','players','message')}; g['state']='pending'
            elif action=='close':
                await conf.game.clear()
                await i.message.edit(content='Sala cerrada.',embed=None,view=None)
                return await reply('Sala cerrada. Los roles anteriores quedan invalidados.')
            if g['state']=='sending' and len(g['delivered'])==len(p): g['state']='active'
            await conf.game.set(g)
            await i.message.edit(embed=self.panel(g),view=self.view,allowed_mentions=discord.AllowedMentions.none())
            if g['state']=='sending':
                return await reply('Faltan privados de: '+', '.join(f'<@{u}>' for u in p if u not in g['delivered'])+'. Habilitad los privados y reintentad; no se cambiarán los roles.')
            await reply('Información enviada por privado.' if action=='role' else 'Sala actualizada.')
