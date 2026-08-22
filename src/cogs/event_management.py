from time import perf_counter
from typing import Literal
import discord
from discord import app_commands
from discord.ext import commands
from discord import ui
from src.settings import get_settings
from src.cogs.event_register import EventRegister
from src.utils.event_class import Event, Machines, Race, test_event
from src.utils.view_utils import NextStep, Mode
from src.utils.db_utils import refresh_event_list
from src.views.setup_menu_view import SetupEventMenuView
from src.views.setup_view_view import SetupOptionMenuView
from src.views.setup_general_view import SetupGeneralView
from src.views.setup_time_view import SetupEventTimeView
from src.views.setup_divteam_view import SetupDivTeamView
from src.views.setup_prix_choose_views import SetupPrixChooseView
from src.views.setup_machine_choose_views import SetupMachineChooseView
from src.views.setup_reg_period_view import SetupRegPeriodView
from src.views.setup_discord_view import SetupDiscordView
from src.views.confirm_view import ConfirmView, SimpleMessageView
from src.fzd_db import (
    get_registration_events, 
    get_db_connection, 
    get_private_prix_options, 
    get_machines
)


class EventMgr(commands.Cog):
    def __init__(self, bot: commands.Bot, event_list: list[str]) -> None:
        self.bot: commands.Bot = bot
        self.event_list: list[str] | None = event_list

    
    ''' Autocomplete methods '''
    async def event_autocomplete(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        options = [event for event in self.event_list if current.lower() in event.lower()]

        # Return up to 25 results (25=discord limit)
        return [app_commands.Choice(name=event, value=f"{event}") for event in options[:25]]

    
    """ Utility Methods """
    @staticmethod
    async def timeout_check(timed_out: bool, interaction: discord.Interaction):
        """ Checking asyncio wait for timeout after each message. Placed in separate method
            to preserve ease of reading in slack command.
        """
        # Check why we stopped waiting
        if timed_out:
            await interaction.followup.send("Selection timed out. Please try again.", ephemeral=True)
        return timed_out
    

    """ Commands """
    @app_commands.command(
        name="event_create_update", description="Create a new event (database safe)"
    )
    async def event_create_update(self, interaction: discord.Interaction):
        """
        """
        self.event_list = await refresh_event_list()
        thumb = discord.File(fp="images/container1.png",filename="container1.png")
        next_view: NextStep | None = None
        mode: Mode = Mode.NEW
        event: Event = Event()
        start = perf_counter()
        async with get_db_connection() as db:
            events_reduced = await get_registration_events(db)
        # events: list[Event] = await EventRegister.get_event_information()
        database_load_time = perf_counter() - start
        print(f"Initial database calls complete: {database_load_time:.4f} seconds")
        next_view = NextStep.MENU
        first_message_response = TRUE

        # Get scheduled_event_id, name, and start time for all registration events
        ...

        while next_view != NextStep.LEAVE:
            match next_view:
                case NextStep.MENU:
                    view = SetupEventMenuView(event_dict_list=events_reduced)
                    if first_message_response:
                        await interaction.response.send_message(view=view, file=thumb)
                        first_message_response = False
                    else:
                        await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return

                    if event == Mode.NEW:
                        mode = Mode.NEW
                        event = Event()
                    else: 
                        mode = Mode.EDIT
                        event = await Event.load_event_from_database(scheduled_event_id=view.choice)
                    next_view = view.next_step

                case NextStep.OPTIONMENU:
                    view = SetupOptionMenuView(event=event)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return

                    match view.choice:
                        case "save":
                            # Confirm view event
                            next_view = NextStep.CONFIRM
                        case "return":
                            # Do not save. Take no action.
                            next_view = NextStep.MENU
                        case "delete":
                            # Are you sure menu
                            ...
                            raise NotImplementedError("Event deletion not yet implemented.")
                            next_view = NextStep.LEAVE
                    next_view = view.next_step
                    view.clear_items()

                case NextStep.GENERAL:
                    # Present the first step menu to user
                    # view = SetupEventTimeView(event=event, mode=mode)
                    view = SetupGeneralView(event=event, mode=mode)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return
                    
                    # Populate event variables into Event object instance
                    event.event_name = view.name
                    event.description = view.description
                    event.mode = view.mode
                    event.scoring = view.scoring
                    event.machine_required = view.machine_required
                    next_view = view.next_step
                    view.clear_items()

                case NextStep.TIME:
                    view = SetupEventTimeView(event=event, mode=mode)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return
                    
                    # Populate event variables into Event object instance
                    event.start_time = view.start_time
                    event.end_time = view.end_time
                    next_view = view.next_step
                    view.clear_items()

                case NextStep.DIVTEAM:
                    # Present the third step menu to user
                    view = SetupDivTeamView(event=event, mode=mode)
                    # await interaction.response.send_message(view=view, file=thumb)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return
                    
                    # Populate event variables into Event object instance
                    event.divisions = view.divisions
                    event.teams = view.teams
                    next_view = view.next_step
                    view.clear_items()

                case NextStep.PRIX:
                    # Get prix options from database
                    async with get_db_connection() as db:
                        race_dict = await get_private_prix_options(db)

                    # Present the prix selection step menu to user
                    view = SetupPrixChooseView(event=event, race_dict=race_dict, mode=mode)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return

                    # Populate prix variables into Event object instance
                    event.races = view.races
                    next_view = view.next_step
                    view.clear_items()

                case NextStep.MACHINE:
                    async with get_db_connection() as db:
                        machine_dict_list = await get_machines(db)
                    # Ensure machine database id is int
                    for machine_dict in machine_dict_list:
                        machine_dict["id"] = int(machine_dict["id"])
                    machine_list = Machines.dict_to_machine(machine_dict_list)

                    # Present machine restriction step to the user
                    view = SetupMachineChooseView(event=event, machine_list=machine_list, mode=mode)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return

                    # Populate machine variables into Event object instance
                    event.machines = view.machines
                    next_view = view.next_step
                    view.clear_items()

                case NextStep.REGPERIOD:
                    view = SetupRegPeriodView(event=event, mode=mode)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return
                    
                    # Populate event variables into Event object instance
                    event.reg_open = view.start_time
                    event.reg_close = view.end_time
                    next_view = view.next_step
                    view.clear_items()

                case NextStep.DISCORD:
                    view = SetupDiscordView(event=event, mode=mode)
                    # await interaction.response.send_message(view=view, file=thumb)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return
                    next_view = view.next_step

                    view.clear_items()

                case NextStep.CONFIRM:
                    # Post final results before committing to database
                    view = ConfirmView(event=event)
                    await interaction.edit_original_response(view=view)
                    timed_out = await view.wait()
                    if await EventMgr.timeout_check(timed_out, interaction): return
 
                    if view.confirmed:
                        # Save to database
                        await event.send_event_to_database()
                        events = EventRegister.get_event_information()
                        # Print result
                        view = SimpleMessageView(f"Event added to database\n{event:detail}")
                        await interaction.edit_original_response(view=view)
                    else:
                        # Print no event created.
                        # await interaction.edit_original_response(content="No event created",view=None)
                        view = SimpleMessageView(f"No event created.")
                        await interaction.edit_original_response(view=view)

                    next_view = view.next_step
                    mode = Mode.EDIT

                case NextStep.CONFIRMDELETE:
                    ...

        self.event_list = await refresh_event_list()

        # # Testing
        # event = test_event()
        # # Save to database
        # print(event)
        # await event.send_event_to_database()
        # # Print result interaction.response.edit_message
        # # await interaction.response.send_message(content=f"Event added to database\n{event:detail}", view=None)
        # await interaction.edit_original_response(content=f"Event added to database\n{event:detail}", view=None)


    """ Commands """
    @app_commands.command(name="json_test", description="test")
    async def json_test(self, interaction: discord.Interaction):
        # async with get_db_connection() as db:
        #     machine_dict_list = await get_machines(db)

        # # Ensure machine database id is int
        # for machine_dict in machine_dict_list:
        #     machine_dict["id"] = int(machine_dict["id"])
        # machine_list = Machines.dict_to_machine(machine_dict_list)

        scheduled_event_id = 717

        # await machine_list.send_machines_to_database(scheduled_event_id)
        # await interaction.response.send_message(
        #     f"Successfully inserted machine list, config_id: {machine_list.config_id}")

        # loaded_machine = await Machines.get_machines_from_database(scheduled_event_id)
        # print(f"loaded machine: {loaded_machine:detail}")

        async with get_db_connection() as db:
            prix_dict_list = await get_private_prix_options(db)
        race_list = Race.dict_to_races(prix_dict_list)

        # race_json = Race.unique_races_to_json(race_list)
        await Race.send_race_options_to_database(race_list, scheduled_event_id)

        # print(f"race json: {race_json}")
        await interaction.response.send_message(
            f"Created a race json")

        loaded_races = await Race.get_event_race_options_from_database(scheduled_event_id)
        for i, race in enumerate(loaded_races):
            print(f"{i}: db_id {race["db_id"]}, name {race["name"]}")

        
        


    # async def cog_load(self):
    #     self.event_create_update.autocomplete("event_choice")(self.event_autocomplete)


async def setup(bot: commands.Bot):
    server_id = get_settings().server_id
    GUILD_ID = discord.Object(id=server_id)
    # Get initial event list. To be refreshed upon /event_create_update calls
    event_list = await refresh_event_list()
    await bot.add_cog(EventMgr(bot, event_list), guild=GUILD_ID)