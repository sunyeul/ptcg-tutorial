from ptcg.battle.player import list_players, load_player


def test_list_players_includes_random() -> None:
    players = list_players()
    assert players == ["random"]


def test_load_random_player() -> None:
    player = load_player("random")
    assert player.name == "random"
    assert len(player.deck) == 60
    assert callable(player.agent)
