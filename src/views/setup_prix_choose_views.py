import discord
from discord import ui
from src.utils.event_class import Event, Race
from src.utils.view_utils import (
    set_step_info,
    highlight_step,
    NextStep, Mode
)

#####################################
# Modal classes
#####################################

# Modal needed to implement setting time


#####################################
# LayoutView classes
#####################################

class SetupPrixChooseView(ui.LayoutView):
    def __init__(self, event: Event, race_dict: list[dict], mode: Mode):
        super().__init__(timeout=300)
        # Internal variables
        self.event_name: str = event.event_name
        self.race_dict: list[dict] = race_dict
        self.step_info: list[str] = set_step_info()
        self.current_step: int = 3
        self.race_counter: int = 0
        self.selected_race: dict | None = None
        self.edit_choice: int | None = None
        self.next_step: NextStep = NextStep.NULL
        self.menu_mode: Mode = mode

        # User choices
        if event.races:
            self.races: list[Race] = event.races
            self.race_counter = len(self.races) + 1
        else:
            self.races: list[Race] | None = []
            self.race_counter = 0

        # Set layout components
        # Top container
        dynamic_title = ui.TextDisplay(
            content=f"## Event: {event.event_name if event.event_name is not None else ''}",
            )
        section_top_image = ui.Thumbnail(
                "attachment://container1.png"
            )
        section_top = ui.Section(
            ui.TextDisplay(highlight_step(self.step_info, self.current_step)),
                accessory=section_top_image
            )
        container_top = ui.Container()
        container_top.add_item(dynamic_title)
        container_top.add_item(ui.Separator(spacing=discord.SeparatorSpacing.small))
        container_top.add_item(section_top)

         # Middle container
        self.prix_select = self.prix_selection(self, race_dict)
        prix_select_row = ui.ActionRow()
        prix_select_row.add_item(self.prix_select)

        self.button_add = self.add_button(self)
        self.button_remove = self.remove_button(self)
        button_row = ui.ActionRow()
        button_row.add_item(self.button_add)
        button_row.add_item(self.button_remove)

        self.edit_remove_select = self.edit_remove_selection(self, self.refresh_remove_options())
        edit_remove_row = ui.ActionRow()
        edit_remove_row.add_item(self.edit_remove_select)

        container_middle = ui.Container()
        container_middle.add_item(
            ui.TextDisplay(
                content="Identify a race type to add?"
                ))
        container_middle.add_item(prix_select_row)
        container_middle.add_item(button_row)
        container_middle.add_item(
            ui.TextDisplay(
                content="Use this dropdown to select a race or prix to remove."
                ))
        container_middle.add_item(edit_remove_row)

        # List of races/prix text container
        self.dynamic_container = ui.Container()
        self.dynamic_text = self.race_listing()
        self.dynamic_container.add_item(self.dynamic_text)

        # Next Step Container
        self.next_button = self.next_step_button(self)
        next_button_section = ui.Section(
                    ui.TextDisplay(content="When you have made your selections..."),
                    accessory=self.next_button
                )
        container_bottom = ui.Container()
        container_bottom.add_item(next_button_section)

        # Set labels and active/inactive of middle (action) container and next button
        self.component_status_manager()

        # Add containers to LayoutView
        self.add_item(container_top)
        self.add_item(container_middle)
        self.add_item(self.dynamic_container)
        self.add_item(container_bottom)
        container_top.accent_color = discord.Colour.dark_purple()
        container_middle.accent_color = discord.Colour.dark_red()
        self.dynamic_container.accent_color = discord.Colour.dark_red()
        container_bottom.accent_color = discord.Colour.dark_red()



    #################################
        # Drowdown classes
    #################################
    class prix_selection(ui.Select):
        def __init__(self, parent_view: ui.LayoutView, race_dict_list):
            self.parent_view = parent_view
            self.race_dict_list = race_dict_list

            self.race_options = []
            for race_dict in race_dict_list:
                self.race_options.append(
                    discord.SelectOption(label=race_dict["name"],
                                         value=race_dict["db_id"])
                )
            super().__init__(options=self.race_options)

        async def callback(self, interaction: discord.Interaction):
            # Assign output to class variable
            id = int(self.values[0])
            self.parent_view.selected_race = [race_dict for race_dict in self.race_dict_list if race_dict["db_id"] == id][0]

            # Set default dropdown option to user's selection
            for option in self.options:
                option.default = (option.value == int(self.values[0]))
            
            self.parent_view.component_status_manager()
            await interaction.response.edit_message(view=self.parent_view)


    class edit_remove_selection(ui.Select):
        def __init__(self, parent_view: ui.LayoutView, remove_options: list[discord.SelectOption]):
            self.parent_view = parent_view

            super().__init__(options=remove_options)

        async def callback(self, interaction: discord.Interaction):
            # Assign output to class variable
            if not self.parent_view.races:
                self.parent_view.edit_choice = None
            else:
                self.parent_view.edit_choice = int(self.values[0])
                # Set default dropdown option to user's selection
                for option in self.options:
                    option.default = (option.value == int(self.values[0]))
            
            self.parent_view.component_status_manager()
            await interaction.response.edit_message(view=self.parent_view)


    #################################
    # Button classes
    #################################

    class add_button(ui.Button):
        def __init__(self, parent_view: ui.LayoutView):
            self.parent_view = parent_view
            super().__init__(label="Add", 
                            style=discord.ButtonStyle.success,
                            disabled=True,
                            )

        async def callback(self, interaction: discord.Interaction):
            self.parent_view.race_counter += 1
            race = Race()
            race.id = self.parent_view.race_counter
            race.db_id = self.parent_view.selected_race["db_id"]
            race.name = self.parent_view.selected_race["name"]
            self.parent_view.races.append(race)
            
            self.parent_view.component_status_manager()
            await interaction.response.edit_message(view=self.parent_view)


    class remove_button(ui.Button):
        def __init__(self, parent_view: ui.LayoutView):
            self.parent_view = parent_view
            super().__init__(label="Remove", 
                            style=discord.ButtonStyle.danger,
                            disabled=True,
                        )

        async def callback(self, interaction: discord.Interaction):
            self.parent_view.races = [race for race in self.parent_view.races if race.id != self.parent_view.edit_choice]

            self.parent_view.component_status_manager()
            await interaction.response.edit_message(view=self.parent_view)


    class next_step_button(ui.Button):
        def __init__(self, parent_view: ui.LayoutView):
              self.parent_view = parent_view
              super().__init__(label="Proceed to Next Step", 
                               style=discord.ButtonStyle.green,
                               disabled=False,
                            )

        async def callback(self, interaction: discord.Interaction):
            match self.parent_view.menu_mode:
                case Mode.NEW:
                    self.parent_view.next_step = NextStep.MACHINE
                case Mode.EDIT:
                    self.parent_view.next_step = NextStep.MENU
                case _:
                    raise ValueError(
                        f"'Mode' must be either {Mode.NEW} or {Mode.EDIT}, not {self.parent_view.menu_mode}.")

            await interaction.response.defer()
            self.parent_view.stop() # This finally releases the view.wait() in calling method


    #################################
    # Class utility methods
    #################################

    def refresh_remove_options(self):
        """
        """
        remove_options = []
        if not self.races:
            remove_options.append(
                discord.SelectOption(label=f"None", value=-1)
            )
        else:
            for race in self.races:
                remove_options.append(
                    discord.SelectOption(label=f"{race.id}: {race.name}",
                                            value=race.id)
                )
            # Set default option
            if self.edit_choice:
                for option in remove_options:
                    option.default = (option.value == self.edit_choice)

        return remove_options
        

    def race_listing(self) -> ui.TextDisplay:
        """ Create the TextDisplay that lists the created divisions/teams.
        """
        race_string = ""
        if self.races:
            race_string += f"**Races:**\n"
            for race in self.races:
                race_string += f"{race.id}: {race.name}\n"
        else:
            race_string = "-"

        return ui.TextDisplay(content=race_string)
        

    def component_status_manager(self):
        """ 
        """    
        # Don't allow addition of race if of item if no item is in dropdown
        if not self.selected_race:
            self.button_add.disabled = True
        else:
            self.button_add.disabled = False

        # Don't allow edit/removal of item if no item is in dropdown
        if not self.races:
            self.edit_remove_select.disabled = True
        else:
            self.edit_remove_select.disabled = False

        # Don't allow remove button if no choice made
        if not self.edit_choice:
            self.button_remove.disabled = True
        else:
            self.button_remove.disabled = False

        # Ensure that id is correct 1->n should a race be removed.
        for i, race in enumerate(self.races, start=1):
            race.id = i

        self.race_counter = len(self.races)
        self.edit_remove_select.options = self.refresh_remove_options()
        
        self.dynamic_container.clear_items()
        self.dynamic_container.add_item(self.race_listing())