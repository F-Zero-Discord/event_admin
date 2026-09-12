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


###############################################
# LayoutViews
###############################################

class SetupOptionMenuView(ui.LayoutView):
    def __init__(self, event: Event):
        super().__init__(timeout=300)
        self.choice: str | None = None
        self.next_step: NextStep = NextStep.NULL

        next_view_info = [
            {"text": "### General Information", "next_view": NextStep.GENERAL},
            {"text": "### Date, Time, and Duration", "next_view": NextStep.TIME},
            {"text": "### Divisions and Teams", "next_view": NextStep.DIVTEAM},
            {"text": "### Race Lineups", "next_view": NextStep.PRIX},
            {"text": "### Allowed Machines", "next_view": NextStep.MACHINE},
            {"text": "### Registration Period", "next_view": NextStep.REGPERIOD},
            {"text": "### Discord Information", "next_view": NextStep.DISCORD},
        ]

        container = ui.Container()
        # Set layout components
        dynamic_title = ui.TextDisplay(
             content=f"## Event: {event.event_name if event.event_name is not None else ''}")
        section_top_image = ui.Thumbnail("attachment://container1.png")
        section_top = ui.Section(
            ui.TextDisplay("Select the section to edit:"),
            accessory=section_top_image
            )
        
        container_top = ui.Container()
        container_top.add_item(dynamic_title)
        container_top.add_item(ui.Separator(spacing=discord.SeparatorSpacing.small))
        container_top.add_item(section_top)

        # Build sections for each event in events
        section_text: list[ui.TextDisplay] = []
        section_button: list[GenericButton] = []
        section: list[ui.Section] = []

        # Select button for each status.next_step
        for i, event in enumerate(next_view_info):
            section_text.append(ui.TextDisplay(
                content=f"### {next_view_info[i]["text"]}"))
            section_button.append(GenericButton(parent_view=self, 
                                        selection_id=None, 
                                        button_label="Go", 
                                        button_color=discord.ButtonStyle.green, 
                                        button_disabled=False, 
                                        next_step=next_view_info[i]["next_view"]
                                            ))
            section.append(ui.Section(section_text[i], accessory=section_button[i]))
            container.add_item(section[i])
        
        # Build the Delete, Cancel, and Save button row
        container.add_item(ui.Separator(spacing=discord.SeparatorSpacing.small))
        container.add_item(ui.ActionRow(
            GenericButton(parent_view=self, 
                            selection_id="delete", 
                            button_label="Delete Event", 
                            button_color=discord.ButtonStyle.red, 
                            button_disabled=False, 
                            next_step=NextStep.MENU
                            ),
            GenericButton(parent_view=self, 
                            selection_id="return", 
                            button_label="Return without Saving", 
                            button_color=discord.ButtonStyle.blurple, 
                            button_disabled=False, 
                            next_step=NextStep.MENU
                            ),
            GenericButton(parent_view=self, 
                            selection_id="save", 
                            button_label="Save and Return", 
                            button_color=discord.ButtonStyle.green, 
                            button_disabled=False, 
                            next_step=NextStep.MENU
                            )
        ))
        self.add_item(container_top)
        self.add_item(container)