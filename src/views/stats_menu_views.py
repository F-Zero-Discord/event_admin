import discord
from discord import ui
from src.utils.event_class import UserStats
from src.utils.view_utils import NextStep
from src.utils.status_policies import user_event_status
from src.views.common import GenericButton
from src.fzd_db import get_db_connection

#####################################
# Modal classes
#####################################

class Race99Modal(ui.Modal):
    def __init__(self, parent_view):
        self.parent_view = parent_view
        super().__init__(title=f"Provide your race statistics.")

        default_99_entries = ""
        default_99_wins = ""

        self.races_99_input = ui.Label(
            text="Under 'F-ZERO 99 CAREER STATS', what is your 'Total Race Entries'?",
            component=ui.TextInput(
                default=default_99_entries,
                style=discord.TextStyle.short,
                max_length=6,
                required=True,
            )
        )
        self.add_item(self.races_99_input)

        self.wins_99_input = ui.Label(
            text="Under 'F-ZERO 99 CAREER STATS', what is your 'Total Wins'?",
            component=ui.TextInput(
                default=default_99_wins,
                style=discord.TextStyle.short,
                max_length=6,
                required=True,
            )
        )
        self.add_item(self.wins_99_input)

    async def on_submit(self, interaction: discord.Interaction):
        # Check for valid input
        if not self.races_99_input.value.isnumeric() or not self.wins_99_input.isnumeric():
            raise ValueError(
                f"'Races' and 'Wins' need to be numeric, not {self.races_99_input.value} and {self.wins_99_input}.")
        else:
            self.parent_view.user_stats.races_99 = int(self.races_99_input.value)
            self.parent_view.user_stats.wins_99 = int(self.wins_99_input.value)
            self.component_status_manager(self)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        # This prints the error straight to your terminal console
        print(f"Error in modal {self.title}: {error}")
        
        # It is highly recommended to notify the user as well
        if not interaction.response.is_done():
            await interaction.response.send_message(
                "Something went wrong while processing your request.", 
                ephemeral=True
            )


class RaceGPModal(ui.Modal):
    def __init__(self, parent_view):
        self.parent_view = parent_view
        super().__init__(title=f"Provide your race statistics.")

        default_gp_races = ""
        default_gp_wins = ""


        self.races_gp_input = ui.Label(
            text="Under 'GRAND PRIX CAREER STATS', what is your 'Total Race Entries'?",
            component=ui.TextInput(
                default=default_gp_races,
                style=discord.TextStyle.short,
                max_length=6,
                required=True,
            )
        )
        self.add_item(self.races_gp_input)

        self.wins_gp_input = ui.Label(
            text="Under 'GRAND PRIX CAREER STATS', what is your 'Total Wins'?",
            component=ui.TextInput(
                default=default_gp_wins,
                style=discord.TextStyle.short,
                max_length=6,
                required=True,
            )
        )
        self.add_item(self.wins_gp_input)

    async def on_submit(self, interaction: discord.Interaction):
        # Check for valid input
        if not self.races_99_input.value.isnumeric() or not self.wins_99_input.isnumeric():
            raise ValueError(
                f"'Races' and 'Wins' need to be numeric, not {self.races_99_input.value} and {self.wins_99_input}.")
        else:
            self.parent_view.user_stats.races_gp = int(self.races_gp_input.value)
            self.parent_view.user_stats.wins_gp = int(self.wins_gp_input.value)
            self.component_status_manager(self)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        # This prints the error straight to your terminal console
        print(f"Error in modal {self.title}: {error}")
        
        # It is highly recommended to notify the user as well
        if not interaction.response.is_done():
            await interaction.response.send_message(
                "Something went wrong while processing your request.", 
                ephemeral=True
            )


class RaceProModal(ui.Modal):
    def __init__(self, parent_view):
        self.parent_view = parent_view
        super().__init__(title=f"Provide your race statistics.")

        default_pro_races = ""
        default_pro_wins = ""

        self.races_pro_input = ui.Label(
            text="Under 'PRO TRACKS CAREER STATS', what is your 'Total Race Entries'?",
            component=ui.TextInput(
                default=default_pro_races,
                style=discord.TextStyle.short,
                max_length=6,
                required=True,
            )
        )
        self.add_item(self.races_pro_input)

        self.wins_pro_input = ui.Label(
            text="Under 'PRO TRACKS CAREER STATS', what is your 'Total Wins'?",
            component=ui.TextInput(
                default=default_pro_wins,
                style=discord.TextStyle.short,
                max_length=6,
                required=True,
            )
        )
        self.add_item(self.wins_pro_input)

    async def on_submit(self, interaction: discord.Interaction):
        # Check for valid input
        if not self.races_99_input.value.isnumeric() or not self.wins_99_input.isnumeric():
            raise ValueError(
                f"'Races' and 'Wins' need to be numeric, not {self.races_99_input.value} and {self.wins_99_input}.")
        else:
            self.parent_view.user_stats.races_pro = int(self.races_pro_input.value)
            self.parent_view.user_stats.wins_pro = int(self.wins_pro_input.value)
            self.component_status_manager(self)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        # This prints the error straight to your terminal console
        print(f"Error in modal {self.title}: {error}")
        
        # It is highly recommended to notify the user as well
        if not interaction.response.is_done():
            await interaction.response.send_message(
                "Something went wrong while processing your request.", 
                ephemeral=True
            )


#################################
# LayoutView classes
#################################

class StatViewHistory99(ui.LayoutView):
    def __init__(self, ggp_dict: dict, recent_dict: dict, user_stats: UserStats):
        super().__init__(timeout=300)
        self.next_step: NextStep = NextStep.NULL
        self.user_stats: UserStats = user_stats

        intro_text = "The following questions will help us determine which Skill Class you should race in. Please go to Workshop → Records in-game, then find the appropriate information."
        best_result_text = "What was your best result during any of the previous GGPs?"
        most_recent_text = "What was your most recent major F-ZERO 99 event that you played in?"

        self.container = ui.Container()
        self.container.add_item(ui.TextDisplay(content="# Provide Your Statistics"))
        self.container.add_item(ui.TextDisplay(content=intro_text))
        self.container.add_item(ui.Separator(spacing=discord.SeparatorSpacing.small))

        self.container.add_item(ui.TextDisplay(content=best_result_text))
        best_selection = self.GGPSelection(self, ggp_dict)
        self.container.add_item(best_selection)

        self.container.add_item(ui.TextDisplay(content=most_recent_text))
        recent_selection = self.RecentSelection(self,recent_dict)
        self.container.add_item(recent_selection)

        self.i99_stat_text = f"F-Zero 99 Career Stats\n\tTotal Races: {
            user_stats.races_regular if user_stats.races_regular else 'None'}/n/t{
                user_stats.wins_regular if user_stats.wins_regular else 'None'}"
        self.i99_stat_button = GenericButton(self)
        self.i99_stats_section = ui.Section(self.i99_stat_text, accessory=self.i99_stat_button)
        self.container.add_item(self.i99_stats_section)

        self.pro_stat_text = f"Pro Tracks Career Stats\n\tTotal Races: {
            user_stats.races_pro if user_stats.races_pro else 'None'}/n/t{
                user_stats.wins_pro if user_stats.wins_pro else 'None'}"
        self.pro_stat_button = GenericButton(self)
        self.pro_stats_section = ui.Section(self.pro_stat_text, accessory=self.pro_stat_button)
        self.container.add_item(self.pro_stats_section)

        self.gp_stat_text = f"Grand Prix Career Stats\n\tTotal Races: {
            user_stats.races_gp if user_stats.races_gp else 'None'}/n/t{
                user_stats.wins_gp if user_stats.wins_gp else 'None'}"
        self.gp_stat_button = GenericButton(self)
        self.gp_stats_section = ui.Section(self.gp_stat_text, accessory=self.gp_stat_button)
        self.container.add_item(self.gp_stats_section)


    #################################
    # Drowdown subclasses
    #################################

    class GGPSelection(ui.Select):
        def __init__(self, parent_view: ui.LayoutView, ggp_dict_list: list[dict]):
            self.parent_view = parent_view

            options = []
            for ggp_dict in ggp_dict_list:
                options.append(discord.SelectOption(label=ggp_dict["name"], 
                                        description=None, 
                                        value=ggp_dict["value"]
                ))
            super().__init__(options=options)

        async def callback(self, interaction: discord.Interaction):
            # Assign output to class variable
            self.parent_view.best_result_id = int(self.values[0])

            # Set default dropdown option to user's selection
            for option in self.options:
                option.default = (int(option.value) == int(self.values[0]))

            self.parent_view.set_status()
            await interaction.response.edit_message(view=self.parent_view)


    class RecentSelection(ui.Select):
        def __init__(self, parent_view: ui.LayoutView, recent_dict_list: list[dict]):
            self.parent_view = parent_view

            options = []
            for recent_dict in recent_dict_list:
                options.append(discord.SelectOption(label=recent_dict["name"], 
                                        description=None, 
                                        value=recent_dict["value"]
                ))
            super().__init__(options=options)

        async def callback(self, interaction: discord.Interaction):
            # Assign output to class variable
            self.parent_view.most_recent_id = int(self.values[0])

            # Set default dropdown option to user's selection
            for option in self.options:
                option.default = (int(option.value) == int(self.values[0]))

            self.parent_view.set_status()
            await interaction.response.edit_message(view=self.parent_view)


    class MachineSelection(ui.Select):
        def __init__(self, parent_view: ui.LayoutView, machine_dict_list: list[dict]):
            self.parent_view = parent_view

            options = []
            for machine_dict in machine_dict_list:
                options.append(discord.SelectOption(label=machine_dict["name"], 
                                        description=None, 
                                        value=machine_dict["value"]
                ))
            super().__init__(options=options)

        async def callback(self, interaction: discord.Interaction):
            # Assign output to class variable
            self.parent_view.machine_id = int(self.values[0])

            # Set default dropdown option to user's selection
            for option in self.options:
                option.default = (int(option.value) == int(self.values[0]))

            self.parent_view.set_status()
            await interaction.response.edit_message(view=self.parent_view)


    #################################
    # Button subclasses
    #################################

    class Button99(ui.Button):
        def __init__(self, parent_view: ui.LayoutView):
            self.parent_view = parent_view
            super().__init__(label="Add", 
                            style=discord.ButtonStyle.green,
                            disabled=False
                        )
        async def callback(self, interaction: discord.Interaction):
            # open modal
            await interaction.response.send_modal(Race99Modal(self.parent_view))


    class ButtonGP(ui.Button):
        def __init__(self, parent_view: ui.LayoutView):
            self.parent_view = parent_view
            super().__init__(label="Add", 
                            style=discord.ButtonStyle.green,
                            disabled=False
                        )
        async def callback(self, interaction: discord.Interaction):
            # open modal
            await interaction.response.send_modal(RaceGPModal(self.parent_view))


    class ButtonGP(ui.Button):
        def __init__(self, parent_view: ui.LayoutView):
            self.parent_view = parent_view
            super().__init__(label="Add", 
                            style=discord.ButtonStyle.green,
                            disabled=False
                        )
        async def callback(self, interaction: discord.Interaction):
            # open modal
            await interaction.response.send_modal(RaceProModal(self.parent_view))


    #################################
    # Class utility methods
    #################################

    def component_status_manager(self):
        """
        """
        self.container.remove_item(self.i99_stats_section)
        self.container.remove_item(self.pro_stats_section)
        self.container.remove_item(self.gp_stats_section)

        self.i99_stat_text = f"F-Zero 99 Career Stats\n\tTotal Races: {
            self.user_stats.races_regular if self.user_stats.races_regular else 'None'}/n/t{
                self.user_stats.wins_regular if self.user_stats.wins_regular else 'None'}"
        self.i99_stat_button = GenericButton(self)
        self.i99_stats_section = ui.Section(self.i99_stat_text, accessory=self.i99_stat_button)
        self.container.add_item(self.i99_stats_section)

        self.pro_stat_text = f"Pro Tracks Career Stats\n\tTotal Races: {
            self.user_stats.races_pro if self.user_stats.races_pro else 'None'}/n/t{
                self.user_stats.wins_pro if self.user_stats.wins_pro else 'None'}"
        self.pro_stat_button = GenericButton(self)
        self.pro_stats_section = ui.Section(self.pro_stat_text, accessory=self.pro_stat_button)
        self.container.add_item(self.pro_stats_section)

        self.gp_stat_text = f"Grand Prix Career Stats\n\tTotal Races: {
            self.user_stats.races_gp if self.user_stats.races_gp else 'None'}/n/t{
                self.user_stats.wins_gp if self.user_stats.wins_gp else 'None'}"
        self.gp_stat_button = GenericButton(self)
        self.gp_stats_section = ui.Section(self.gp_stat_text, accessory=self.gp_stat_button)
        self.container.add_item(self.gp_stats_section)


class StatViewHistoryClassic(ui.LayoutView):
    def __init__(self, ggp_dict: dict, recent_dict: dict, user_stats: UserStats):
        super().__init__(timeout=300)
        self.next_step: NextStep = NextStep.NULL
        self.user_stats: UserStats = user_stats

        intro_text = "The following questions will help us determine which Skill Class you should race in. Please go to Workshop → Records in-game, then find the appropriate information."

        