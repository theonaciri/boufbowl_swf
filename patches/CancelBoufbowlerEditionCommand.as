package com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.controller
{
   import com.ankamagames.boufbowl.client.match.strategic.model.IClubBoufbowlerModel;
   import com.ankamagames.boufbowl.client.premiumservice.boufbowlercustomisation.model.BoufbowlerEditionModel;
   import com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.model.ClubEditionModel;
   import com.ankamagames.boufbowl.client.premiumservice.common.view.Views;
   import com.ankamagames.xgaming.utils.injection.module.event.DisplayViewEvent;
   import org.robotlegs.mvcs.Command;
   
   public class CancelBoufbowlerEditionCommand extends Command
   {
      
      private var _boufbowlerEdition:BoufbowlerEditionModel;
      
      private var _clubEdition:ClubEditionModel;
      
      public function CancelBoufbowlerEditionCommand(param1:BoufbowlerEditionModel, param2:ClubEditionModel)
      {
         super();
         this._boufbowlerEdition = param1;
         this._clubEdition = param2;
      }
      
      override public function execute() : void
      {
         var boufbowler:IClubBoufbowlerModel = null;
         // Cancel the player on screen only: the others were accepted when leaving them.
         for each(boufbowler in this._boufbowlerEdition.editedBoufbowlers(this._clubEdition.customizedClub,false))
         {
            this._clubEdition.updateBoufbowler(boufbowler);
         }
         dispatch(new DisplayViewEvent(Views.CLUB_EDITOR_VIEW));
      }
   }
}

