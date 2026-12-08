from .samuraisword import SamuraiSword

async def setup(bot):
    await bot.add_cog(SamuraiSword(bot))
