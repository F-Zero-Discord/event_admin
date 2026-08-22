import traceback
import discord
from discord import ui
from src.utils.event_class import Event
from src.utils.view_utils import (
    discord_timestamp,
    NextStep
)


#################################
# Button classes
#################################
class GenericButton(ui.Button):
    def __init__(self, parent_view: ui.LayoutView,
                 selection_id: int | None,
                 button_label: str, 
                 button_color: discord.ButtonStyle, 
                 button_disabled: bool,
                 next_step: NextStep):
        self.parent_view = parent_view
        self.selection_id = selection_id
        self.next_step = next_step
        super().__init__(label=button_label, style=button_color, disabled=button_disabled)

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.choice = self.selection_id
        self.parent_view.next_step = self.next_step

        self.disabled = True
        await interaction.response.defer()
        self.parent_view.stop()

    async def on_error(self, error: Exception, item: discord.ui.Item, interaction: discord.Interaction) -> None:
        # Print the traceback to your console for debugging
        traceback.print_exception(type(error), error, error.__traceback__)
        
        # Inform the user safely via interaction response or followup
        message = "An unexpected error occurred while processing your click."
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)


class SetupEventMenuView(ui.LayoutView):
    def __init__(self, event_dict_list: list[dict]):
        super().__init__(timeout=300)
        self.next_step: NextStep = NextStep.NULL
        self.choice: Event | None = None

        container = ui.Container()
        container.add_item(ui.TextDisplay(content="# Manage Registration Events"))
        container.add_item(ui.Separator(spacing=discord.SeparatorSpacing.small))
        container.add_item(ui.TextDisplay(content="Select an event to modify:"))

        # Build sections for each event in events
        section_text: list[ui.TextDisplay] = []
        section_button: list[GenericButton] = []

        # Select button for each status.next_step
        for i, event_dict in enumerate(event_dict_list):
            section_text.append(ui.TextDisplay(
                content=f"### {event_dict["event_name"]}\n\t{discord_timestamp(event_dict["start_time"], "long")}"))
            section_button.append(GenericButton(parent_view=self, 
                                        selection_id=event_dict["scheduled_event_id"], 
                                        button_label="Edit", 
                                        button_color=discord.ButtonStyle.green, 
                                        button_disabled=False, 
                                        next_step=NextStep.OPTIONMENU
                                            ))
            container.add_item(ui.Section(section_text[i], accessory=section_button[i]))

        # Build the Cancel button section
        container.add_item(ui.Separator(spacing=discord.SeparatorSpacing.small))
        container.add_item(ui.ActionRow(
            GenericButton(parent_view=self, 
                            selection_id=None, 
                            button_label="Create New", 
                            button_color=discord.ButtonStyle.green, 
                            button_disabled=False, 
                            next_step=NextStep.GENERAL
                            ),
            GenericButton(parent_view=self, 
                            selection_id=None, 
                            button_label="Leave", 
                            button_color=discord.ButtonStyle.red, 
                            button_disabled=False, 
                            next_step=NextStep.LEAVE
                            )
        ))

        self.add_item(container)