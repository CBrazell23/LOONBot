import discord
from discord.ext import commands
from discord.ui import View
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.messages = True
intents.message_content = True 
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

class VerifyButtonView(View):
    def __init__(self):
        super().__init__(timeout=None)

    async def add_users_with_retry(self, thread, members):
        for member in members:
            try:
                await thread.add_user(member)
            except discord.errors.HTTPException as e:
                if e.status == 429:
                    retry_after = e.retry_after
                    print(f"Rate-limited, retrying after {retry_after} seconds...")
                    await asyncio.sleep(retry_after)
                    await thread.add_user(member)

    @discord.ui.button(label="Verify for new role", style=discord.ButtonStyle.primary)
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        user = interaction.user
        guild = interaction.guild
        channel = interaction.channel

        await interaction.response.defer(ephemeral=True)

        # Ensure only Verifiers get Pinged
        verifier = discord.utils.get(guild.roles, name="God Role Verifier")

        nickname = user.nick if user.nick else user.name
        thread_name = f"Verification for {nickname}"
        thread = await channel.create_thread(
            name=thread_name,
            type=discord.ChannelType.private_thread,
            reason="Verification for new role",
            invitable=False
        )

        # Send a message to introduce the thread purpose
        intro_message = (
            f"Hello {user.mention}, leaders will be here shortly to assist you. "
            "Please provide what role(s) you're applying for and evidence that you've achieved it"
        )
        await thread.send(intro_message)

        # Add the user and Leader role members to the thread
        await self.add_users_with_retry(thread, [user] + [member for member in guild.members if verifier in member.roles])

        await interaction.followup.send(
            f"A private thread '{thread_name}' has been created for your verification.",
            ephemeral=True
        )

class RoleButtonView(View):
    def __init__(self):
        super().__init__(timeout=None)

    async def handle_interaction(self, interaction: discord.Interaction, role_prefix: str):
        user = interaction.user
        guild = interaction.guild

        await interaction.response.defer(ephemeral=True)

        # Check if they already have role
        custom_roles = [
            role for role in user.roles if role.name.startswith(f"{user.nick if user.nick else user.name}")
        ]

        # Check the roles the user has in the specified group
        roles = [role.name for role in user.roles if role.name.startswith(role_prefix)]
        if not roles:
            # User does not have any roles in this group
            await interaction.followup.send(
                "Sorry, you have not yet attained this role.",
                ephemeral=True
            )
            return

        # Determine the highest tier the user has
        tiers = ["Bronze", "Gold", "Diamond"]
        highest_tier = max(roles, key=lambda role: tiers.index(role.split(role_prefix)[-1]))

        # Use the server nickname else Discord username
        nickname = user.nick if user.nick else user.name
        custom_role_name = f"{nickname}{highest_tier}"

        # Check if the user already has the custom role
        existing_role = discord.utils.get(user.roles, name=custom_role_name)
        if existing_role:
            # If the role already exists, remove it and return
            await user.remove_roles(existing_role)
            await asyncio.sleep(1)
            await existing_role.delete()
            await interaction.followup.send(
                f"You are no longer displaying the {role_prefix} icon",
                ephemeral=True
            )
            return

        for role in custom_roles:
            await user.remove_roles(role)
            await asyncio.sleep(1)
            await role.delete()

        # Load the role icon file
        icon_file_name = f"RoleIcons/{highest_tier}.png"

        try:
            with open(icon_file_name, "rb") as icon_file:
                icon_data = icon_file.read()
                new_role = await guild.create_role(
                    name=custom_role_name,
                    display_icon=icon_data
                )
            await user.add_roles(new_role)
            await interaction.followup.send(f"You are now displaying the {role_prefix} icon at the {highest_tier.split(role_prefix)[-1]} tier.", ephemeral=True)
        except FileNotFoundError:
            await interaction.followup.send(
                f"Role assigned, but the icon file `{icon_file_name}` was not found.",
                ephemeral=True
            )

    @discord.ui.button(label="Spoonfed", style=discord.ButtonStyle.grey)
    async def spoonfed_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_interaction(interaction, "Spoonfed")

    @discord.ui.button(label="O3 Chad", style=discord.ButtonStyle.grey)
    async def moonlight_dancer_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_interaction(interaction, "O3Chad")

    @discord.ui.button(label="Exalted", style=discord.ButtonStyle.grey)
    async def exalted_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_interaction(interaction, "Exalted")

    @discord.ui.button(label="Famous", style=discord.ButtonStyle.grey)
    async def famous_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_interaction(interaction, "Famous")

    @discord.ui.button(label="Void Walker", style=discord.ButtonStyle.grey)
    async def void_walker_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_interaction(interaction, "VoidWalker")

    @discord.ui.button(label="Shattered King", style=discord.ButtonStyle.grey)
    async def shattered_king_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_interaction(interaction, "ShatteredKing")

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

# Commands
@bot.command()
@commands.has_permissions(administrator=True)
async def setup_buttons(ctx):
    print(f"Command '!setup_buttons' triggered by {ctx.author}")
    try:
        view = RoleButtonView()
        await ctx.send("Select which role you would like to show off:", view=view)
        print("Buttons sent successfully!")
    except Exception as e:
        print(f"Error sending buttons: {e}")

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_verification(ctx):
    print(f"Command '!setup_verification' triggered by {ctx.author}")
    try:
        view = VerifyButtonView()
        await ctx.send("Click the button below to verify for a new role:", view=view)
        print("Verification button sent successfully!")
    except Exception as e:
        print(f"Error sending verification button: {e}")

bot.run(TOKEN)
