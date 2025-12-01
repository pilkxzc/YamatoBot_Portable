from PyInstaller.utils.hooks import collect_submodules

# Ensure all discord.py submodules are included
hiddenimports = collect_submodules('discord')
hiddenimports += collect_submodules('discord.ext')
hiddenimports += [
    'discord.gateway',
    'discord.http',
    'discord.state',
    'discord.voice_client',
    'discord.opus',
    'discord.player',
    'discord.errors',
    'discord.enums',
    'discord.permissions',
    'discord.colour',
    'discord.embed',
    'discord.file',
    'discord.member',
    'discord.user',
    'discord.message',
    'discord.channel',
    'discord.guild',
    'discord.role',
    'discord.invite',
    'discord.webhook',
    'discord.ext.commands.errors',
    'discord.ext.commands.cooldowns',
    'discord.ext.commands.context',
    'discord.ext.commands.core',
    'discord.ext.commands.converter',
    'discord.ext.commands.view',
]