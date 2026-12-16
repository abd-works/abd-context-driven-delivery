# Add-a-class near miss and an undone edit read again

From card 74a760f4e2c9. ooad-class.new_class_after on ooad-model.md (634 cards) takes 0.92 s to answer and 1.2 s until its drawing is written, against 1 s. An edit that fails partway is taken back by reading its files again (FilesOfEdit._taken_back, harness/graph): 2.3 s profiled for a new_class_after of a class already on the card.
