import discord
from discord import ui
from src.utils.event_class import Event, Machine, Machines
from src.utils.view_utils import (
    set_step_info,
    highlight_step,
    NextStep, Mode
)

#####################################
# Modal classes
#####################################


#####################################
# LayoutView classes
#####################################

class SetupMachineChooseView(ui.LayoutView):
    def __init__(self, event: Event, machine_list: Machines, mode: Mode):
        super().__init__(timeout=300)
        # Internal variables
        self.event_name: str = event.event_name
        self.excluded_machines: Machines = Machines()
        self.step_info: list[str] = set_step_info()
        self.current_step: int = 4
        self.add_machine: Machine | None = None
        self.remove_machine: Machine | None = None
        self.next_view: NextStep = NextStep.NULL
        self.menu_mode: Mode = mode

        # User choices
        if event.machines:
            self.machines: Machines = event.machines
            excluded_machines = list(set(self.machines) ^ set(machine_list))
            self.excluded_machines.machines = excluded_machines
        else:
            self.machines: Machines = machine_list
            self.excluded_machines = Machines()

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
        add_options, remove_options = self.refresh_add_remove_options()
        self.machine_select = self.machine_selection(self, add_options)
        machine_select_row = ui.ActionRow()
        machine_select_row.add_item(self.machine_select)

        self.button_add = self.add_button(self)
        self.button_remove = self.remove_button(self)
        button_row = ui.ActionRow()
        button_row.add_item(self.button_add)
        button_row.add_item(self.button_remove)

        self.edit_remove_select = self.edit_remove_selection(self, remove_options)
        edit_remove_row = ui.ActionRow()
        edit_remove_row.add_item(self.edit_remove_select)

        container_middle = ui.Container()
        container_middle.add_item(
            ui.TextDisplay(
                content="Identify a machine type to add?"
                ))
        container_middle.add_item(machine_select_row)
        container_middle.add_item(button_row)
        container_middle.add_item(
            ui.TextDisplay(
                content="Use this dropdown to select a machine to remove."
                ))
        container_middle.add_item(edit_remove_row)

        # List of machines text container
        self.dynamic_container = ui.Container()
        self.dynamic_text = self.machine_listing()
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
    class machine_selection(ui.Select):
        def __init__(self, parent_view: ui.LayoutView, add_options: list[discord.SelectOption]):
            self.parent_view = parent_view

            super().__init__(options=add_options)

        async def callback(self, interaction: discord.Interaction):
            # Assign output to class variable
            id = int(self.values[0])
            self.parent_view.add_machine = [machine for machine in self.parent_view.excluded_machines.machines if machine.db_id == id][0]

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
            if not self.parent_view.machines:
                self.parent_view.edit_choice = None
            else:
                db_id = int(self.values[0])
                self.parent_view.remove_machine = [machine for machine in self.parent_view.machines.machines if machine.db_id == db_id][0]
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
            self.parent_view.machines.append(self.parent_view.add_machine)
            self.parent_view.excluded_machines.remove(self.parent_view.add_machine)
            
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
            self.parent_view.excluded_machines.append(self.parent_view.remove_machine)
            self.parent_view.machines.remove(self.parent_view.remove_machine)
            self.parent_view.remove_machine = None
            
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
                    self.parent_view.next_view = NextStep.REGPERIOD
                case Mode.EDIT:
                    self.parent_view.next_view = NextStep.MENU
                case _:
                    raise ValueError(
                        f"'Mode' must be either {Mode.NEW} or {Mode.EDIT}, not {self.parent_view.menu_mode}.")

            await interaction.response.defer()
            self.parent_view.stop() # This finally releases the view.wait() in calling method


    #################################
    # Class utility methods
    #################################

    def refresh_add_remove_options(self):
        """
        """
        add_options = []
        if not self.excluded_machines.machines:
            add_options.append(
                discord.SelectOption(label=f"None", value=-1)
            )
        else:
            for machine in self.excluded_machines.machines:
                add_options.append(
                    discord.SelectOption(label=f"{machine.db_id}: {machine.name}",
                                            value=machine.db_id)
                )
            # Set default option
            if self.add_machine:
                for option in add_options:
                    option.default = (option.value == self.add_machine.db_id)

        remove_options = []
        if not self.machines.machines:
            remove_options.append(
                discord.SelectOption(label=f"None", value=-1)
            )
        else:
            for machine in self.machines.machines:
                remove_options.append(
                    discord.SelectOption(label=f"{machine.db_id}: {machine.name}",
                                            value=machine.db_id)
                )
            # Set default option
            if self.remove_machine:
                for option in remove_options:
                    option.default = (option.value == self.remove_machine.db_id)

        return add_options, remove_options
        

    def machine_listing(self) -> ui.TextDisplay:
        """ Create the TextDisplay that lists the created divisions/teams.
        """
        machine_string = ""
        if self.machines:
            machine_string += f"**Machines to be used in the event:**\n"
            for machine in self.machines.machines:
                machine_string += f"{machine.db_id}: {machine.name}\n"
        else:
            machine_string = "-"

        return ui.TextDisplay(content=machine_string)
        

    def component_status_manager(self):
        """ 
        """    
        # Don't allow addition of machine if of item if no item is in dropdown
        if not self.add_machine:
            self.button_add.disabled = True
        else:
            self.button_add.disabled = False

        # Don't allow addition of a machine if all are already chosen
        if not self.excluded_machines:
            self.machine_select.disabled = True
        else:
            self.machine_select.disabled = False

        # Don't allow edit/removal of item if no item is in dropdown
        if not self.machines:
            self.edit_remove_select.disabled = True
        else:
            self.edit_remove_select.disabled = False

        # Don't allow remove button if no choice made
        if not self.remove_machine:
            self.button_remove.disabled = True
        else:
            self.button_remove.disabled = False
        
        add_options, remove_options = self.refresh_add_remove_options()
        self.machine_select.options = add_options
        self.edit_remove_select.options = remove_options
        
        self.dynamic_container.clear_items()
        self.dynamic_container.add_item(self.machine_listing())