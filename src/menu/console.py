"""Console-based user interface for Game Operations System."""
from typing import Optional, List
from datetime import datetime
import random

from src.models.entities import Player, Match, PlayerMatchStats
from src.services.services import (
    PlayerService, MatchService, LeaderboardService,
    SuspiciousDetectionService, MatchmakingService
)
from src.repositories.repositories import (
    PlayerRepository, MatchRepository, PlayerMatchStatsRepository,
    SuspiciousFlagRepository, LeaderboardRepository, MatchInvitationRepository
)


class GameOpsConsole:
    """Main console interface for Game Operations System."""
    
    def __init__(self):
        """Initialize all services."""
        # Initialize repositories
        self.player_repo = PlayerRepository()
        self.match_repo = MatchRepository()
        self.stats_repo = PlayerMatchStatsRepository()
        self.suspicious_repo = SuspiciousFlagRepository()
        self.leaderboard_repo = LeaderboardRepository()
        self.invitation_repo = MatchInvitationRepository()
        
        # Initialize services
        self.player_service = PlayerService(self.player_repo)
        self.match_service = MatchService(
            self.match_repo,
            self.player_repo,
            self.stats_repo,
            self.player_service
        )
        self.leaderboard_service = LeaderboardService(
            self.leaderboard_repo,
            self.player_repo,
            self.match_repo
        )
        self.suspicious_service = SuspiciousDetectionService(
            self.suspicious_repo,
            self.player_repo,
            self.match_repo
        )
        self.matchmaking_service = MatchmakingService(
            self.player_repo,
            self.player_service,
            self.match_service
        )
        
        self.current_player: Optional[Player] = None
    
    def run(self):
        """Run the main console loop."""
        self._print_banner()
        
        while True:
            if not self.current_player:
                self._show_main_menu()
            else:
                self._show_player_menu()
    
    def _print_banner(self):
        """Print application banner."""
        print("\n" + "="*70)
        print("🎮 GAME OPERATIONS SYSTEM - Weekend Gaming Event Management".center(70))
        print("="*70 + "\n")
    
    def _show_main_menu(self):
        """Show main menu when no player selected."""
        print("\n--- Main Menu ---")
        print("1. Register New Player")
        print("2. Select Player (Login)")
        print("3. View All Players")
        print("4. Exit")
        print("-" * 40)
        
        choice = input("Enter choice (1-4): ").strip()
        
        if choice == "1":
            self._register_player()
        elif choice == "2":
            self._select_player()
        elif choice == "3":
            self._view_all_players()
        elif choice == "4":
            print("\nThank you for using Game Ops System. Goodbye!")
            exit()
        else:
            print("Invalid choice. Please try again.")
    
    def _register_player(self):
        """Register a new player."""
        print("\n--- Register New Player ---")
        username = input("Enter username: ").strip()
        
        regions = ["NA", "EU", "ASIA", "OCEANIA"]
        print("Available regions: " + ", ".join(regions))
        region = input("Enter region: ").strip().upper()
        
        if region not in regions:
            print(f"Invalid region. Please choose from: {', '.join(regions)}")
            return
        
        success, msg, player = self.player_service.register_player(username, region)
        if success:
            print(f"\n✓ {msg}")
            print(f"  Player ID: {player.player_id}")
            print(f"  Initial Skill Rating: {player.skill_rating:.0f}")
            print(f"  Ping: {player.avg_ping:.0f}ms")
        else:
            print(f"\n✗ {msg}")
    
    def _select_player(self):
        """Select a player to login."""
        print("\n--- Select Player ---")
        username = input("Enter username: ").strip()
        
        player = self.player_service.get_player_by_username(username)
        if player:
            self.current_player = player
            print(f"\n✓ Logged in as {player.username}")
            print(f"  Region: {player.region}")
            print(f"  Skill Rating: {player.skill_rating:.0f}")
            print(f"  Matches Played: {player.matches_played}")
        else:
            print(f"\n✗ Player '{username}' not found")
    
    def _view_all_players(self):
        """View all registered players."""
        players = self.player_service.get_all_players()
        
        if not players:
            print("\nNo players registered yet.")
            return
        
        print(f"\n--- All Registered Players ({len(players)}) ---")
        print(f"{'Username':<20} {'Region':<10} {'Skill':<8} {'Status':<15}")
        print("-" * 53)
        
        for player in players:
            status = "🚩 SUSPICIOUS" if player.suspicious_flag else "✓ Normal"
            print(f"{player.username:<20} {player.region:<10} "
                  f"{player.skill_rating:<8.0f} {status:<15}")
    
    def _show_player_menu(self):
        """Show menu for logged-in player."""

        print(f"\n--- Player Menu ({self.current_player.username}) ---")
        print("1. View Profile")
        print("2. View Match History")
        print("3. Send Match Invitation")
        print("4. Enter Random Matchmaking")
        print("5. Simulate Match")
        print("6. View Global Leaderboard")
        print("7. View Region Leaderboard")
        print("8. View Suspicious Players")
        print("9. Logout")
        print("-" * 40)

        choice = input("Enter choice (1-9): ").strip()

        if choice == "1":
            self._view_profile()

        elif choice == "2":
            self._view_match_history()

        elif choice == "3":
            self._send_invitation()

        elif choice == "4":
            self._enter_random_matchmaking()

        elif choice == "5":

            print("\n1. Auto Simulation")
            print("2. Manual Simulation")

            mode = input(
                "Choose simulation mode (1-2): "
            ).strip()

            if mode == "1":
                self._simulate_and_submit_match()

            elif mode == "2":
                self._manual_match_input()

            else:
                print("Invalid option")

        elif choice == "6":
            self._view_global_leaderboard()

        elif choice == "7":
            self._view_region_leaderboard()

        elif choice == "8":
            self._view_suspicious_players()

        elif choice == "9":
            self.current_player = None
            print("✓ Logged out")

        else:
            print("Invalid choice.")
    
    def _view_profile(self):
        """View current player profile."""
        player = self.current_player
        rank_info = self.leaderboard_service.get_player_rank(player.player_id)
        
        print(f"\n--- Player Profile: {player.username} ---")
        print(f"Player ID: {player.player_id}")
        print(f"Region: {player.region}")
        print(f"Skill Rating: {player.skill_rating:.0f}")
        print(f"Avg Ping: {player.avg_ping:.0f}ms")
        print(f"Matches Played: {player.matches_played}")
        print(f"Wins: {player.wins}")
        print(f"Total Score: {player.total_score}")
        print(f"Status: {'🚩 SUSPICIOUS' if player.suspicious_flag else '✓ Normal'}")
        
        if rank_info:
            rank, entry = rank_info
            print(f"Global Rank: #{rank}")
            print(f"Leaderboard Score: {entry.leaderboard_score:.2f}")
        
        print(f"Joined: {player.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def _view_match_history(self):
        """View match history for current player."""
        matches = self.match_service.get_player_matches(self.current_player.player_id)
        
        if not matches:
            print("\nNo matches yet.")
            return
        
        print(f"\n--- Match History ({len(matches)} matches) ---")
        print(f"{'Match ID':<20} {'Type':<10} {'Status':<10} {'Date':<20}")
        print("-" * 60)
        
        for match in matches[:10]:  # Show last 10
            stats = match.get_participant(self.current_player.player_id)
            if stats:
                print(f"{match.match_id[:20]:<20} {match.match_type:<10} "
                      f"{match.status:<10} {match.created_at.strftime('%Y-%m-%d %H:%M:%S'):<20}")
                print(f"  └─ Score: {stats.score}, Kills: {stats.kills}, "
                      f"Deaths: {stats.deaths}, Ping: {stats.ping_ms}ms")
    
    def _send_invitation(self):
        """Send match invitation to another player."""
        print("\n--- Send Match Invitation ---")
        target_username = input("Enter target player username: ").strip()
        
        success, msg = self.matchmaking_service.send_invitation(
            self.current_player,
            target_username
        )
        
        if success:
            print(f"\n✓ {msg}")
            
            # Simulate acceptance
            accept = input("Simulate acceptance? (yes/no): ").strip().lower()
            if accept == "yes":
                target_player = self.player_service.get_player_by_username(target_username)
                if target_player:
                    self._create_and_play_match(
                        [self.current_player, target_player],
                        "INVITE"
                    )
        else:
            print(f"\n✗ {msg}")
    
    def _enter_random_matchmaking(self):
        """Enter random matchmaking queue."""
        print("\n--- Random Matchmaking ---")
        print("Searching for opponents with similar skill level...")
        
        matched = self.matchmaking_service.find_random_match(self.current_player)
        
        if matched:
            print(f"✓ Found {len(matched)} opponent(s)!")
            for p in matched:
                print(f"  - {p.username} (Skill: {p.skill_rating:.0f}, Region: {p.region})")
            
            confirm = input("Accept match? (yes/no): ").strip().lower()
            if confirm == "yes":
                self._create_and_play_match(
                    [self.current_player] + matched,
                    "RANDOM"
                )
        else:
            print("✗ No suitable opponents found. Try again later.")
    
    def _simulate_and_submit_match(self):
        """Simulate a match with a randomly selected opponent."""
        print("\n--- Simulate Match & Submit Results ---")
        
        # Get all other players
        all_players = self.player_service.get_all_players()
        opponents = [p for p in all_players if p.player_id != self.current_player.player_id]
        
        if not opponents:
            print("✗ No other players available for simulation")
            return
        
        # Select random opponent
        opponent = random.choice(opponents)
        print(f"Selected opponent: {opponent.username} (Skill: {opponent.skill_rating:.0f})")
        
        self._create_and_play_match([self.current_player, opponent], "RANDOM")

    def _manual_match_input(self):
        """Manual match simulation for demo."""

        print("\n--- Manual Match Simulation ---")

        all_players = self.player_service.get_all_players()

        opponents = [
            p for p in all_players
            if p.player_id != self.current_player.player_id
            and not p.suspicious_flag
        ]

        if not opponents:
            print("✗ No opponent available")
            return

        print("\nAvailable Opponents:")

        for idx, player in enumerate(opponents, start=1):
            print(
                f"{idx}. {player.username} "
                f"({player.region})"
            )

        try:
            choice = int(
                input("Choose opponent: ")
            ) - 1

            opponent = opponents[choice]

        except:
            print("Invalid selection")
            return

        players = [
            self.current_player,
            opponent
        ]

        match = self.match_service.create_match(
            "RANDOM",
            players
        )

        if not match:
            print("✗ Match creation failed")
            return

        self.match_service.start_match(match)

        player_stats = []

        print(
            "\nEnter match stats manually"
        )

        duration = int(
            input(
                "\nMatch Duration (seconds): "
            )
        )

        match.duration_seconds = duration

        for player in players:

            print(
                f"\n--- Stats for "
                f"{player.username} ---"
            )

            score = int(input("Score: "))
            kills = int(input("Kills: "))
            deaths = int(input("Deaths: "))
            ping = int(input("Ping(ms): "))

            stats = PlayerMatchStats(
                player_id=player.player_id,
                match_id=match.match_id,
                score=score,
                kills=kills,
                deaths=deaths,
                ping_ms=ping
            )

            player_stats.append(stats)

        print("\nSubmitting results...")

        self.match_service.submit_match_result(
            match,
            player_stats
        )

        print(
            "\n✓ Match completed"
        )

        suspicious = (
            self.suspicious_service
            .get_suspicious_players()
        )

        suspicious_names = [
            p.username
            for p, _ in suspicious
        ]

        if (
            self.current_player.username
            in suspicious_names
        ):
            print(
                "\n⚠ YOU HAVE BEEN "
                "FLAGGED AS "
                "SUSPICIOUS"
            )

        elif (
            opponent.username
            in suspicious_names
        ):
            print(
                f"\n⚠ {opponent.username} "
                "FLAGGED "
                "SUSPICIOUS"
            )

        else:
            print(
                "\n✓ No suspicious "
                "activity detected"
            )

        print(
            "\n✓ Leaderboard "
            "updated"
        )
    
    def _create_and_play_match(self, players: List[Player], match_type: str):
        """Create match, simulate play, and submit results."""
        print(f"\nCreating {match_type} match...")
        
        match = self.match_service.create_match(match_type, players)
        if not match:
            print("✗ Failed to create match")
            return
        
        print(f"✓ Match created: {match.match_id}")
        print("Starting match simulation...")
        
        # Start match
        self.match_service.start_match(match)
        
        # Simulate match (random scores)
        player_stats = []
        print("\nSimulating match gameplay...")
        
        for player in players:
            # Generate realistic stats
            score = random.randint(1000, 5000)
            kills = random.randint(5, 25)
            deaths = random.randint(2, 15)
            ping = random.randint(20, 150)
            
            stats = PlayerMatchStats(
                player_id=player.player_id,
                match_id=match.match_id,
                score=score,
                kills=kills,
                deaths=deaths,
                ping_ms=ping
            )
            player_stats.append(stats)
            print(f"  {player.username}: Score={score}, K={kills}, D={deaths}, Ping={ping}ms")
        
        # Submit results
        print("\nSubmitting match results...")
        self.match_service.submit_match_result(match, player_stats)
        
        print("✓ Match completed and results submitted!")
        print("\nLeaderboard updated automatically 📊")
    
    def _view_global_leaderboard(self):
        """View global leaderboard."""
        leaderboard = self.leaderboard_service.get_global_leaderboard()
        
        if not leaderboard:
            print("\nLeaderboard is empty.")
            return
        
        print(f"\n--- Global Leaderboard ({len(leaderboard)} players) ---")
        print(f"{'Rank':<6} {'Player':<20} {'Score':<10} {'Matches':<10} {'W/L':<8}")
        print("-" * 54)
        
        for entry in leaderboard[:20]:  # Top 20
            wr = f"{entry.wins}/{entry.matches_played - entry.wins}"
            print(f"{entry.rank:<6} {entry.username:<20} {entry.leaderboard_score:<10.2f} "
                  f"{entry.matches_played:<10} {wr:<8}")
    
    def _view_region_leaderboard(self):
        """View region-specific leaderboard."""
        region = input("Enter region (NA/EU/ASIA/OCEANIA): ").strip().upper()
        
        leaderboard = self.leaderboard_service.get_region_leaderboard(region)
        
        if not leaderboard:
            print(f"\nNo players in {region} region.")
            return
        
        print(f"\n--- {region} Region Leaderboard ({len(leaderboard)} players) ---")
        print(f"{'Rank':<6} {'Player':<20} {'Score':<10} {'Matches':<10} {'W/L':<8}")
        print("-" * 54)
        
        for entry in leaderboard[:15]:  # Top 15
            wr = f"{entry.wins}/{entry.matches_played - entry.wins}"
            print(f"{entry.rank:<6} {entry.username:<20} {entry.leaderboard_score:<10.2f} "
                  f"{entry.matches_played:<10} {wr:<8}")
    
    def _view_suspicious_players(self):
        """View suspicious players and removal from leaderboard."""
        suspicious_list = self.suspicious_service.get_suspicious_players()
        
        if not suspicious_list:
            print("\nNo suspicious players detected.")
            return
        
        print(f"\n--- Suspicious Players ({len(suspicious_list)}) ---")
        print(f"{'Player':<20} {'Reason':<30} {'Severity':<10}")
        print("-" * 60)
        
        for player, flags in suspicious_list:
            for flag in flags:
                severity_icon = "🔴" if flag.severity == "CRITICAL" else "🟠" if flag.severity == "HIGH" else "🟡"
                print(f"{player.username:<20} {flag.reason[:28]:<30} {severity_icon} {flag.severity:<7}")
            print()
        
        print("ℹ️  Suspicious players are automatically removed from leaderboard")
        print("    and prevented from random matchmaking.")


def main():
    """Entry point for the application."""
    console = GameOpsConsole()
    console.run()


if __name__ == "__main__":
    main()
