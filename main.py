import pygame
import math
import sys
import random

pygame.init()

# Constants
WIDTH, HEIGHT = 600, 400
FPS = 60
RADIUS = 20

# Colors
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
LIGHT_BLUE = (173, 216, 230, 100)
YELLOW = (255, 255, 0, 120)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
ORANGE = (255, 165, 0)

class Guard:
    def __init__(self, x, y, angle, guards_group, is_alert=None):
        self.x = x
        self.y = y
        self.angle = angle
        self.radius = RADIUS
        self.fov_angle = 30
        self.fov_distance = 350
        self.guards_group = guards_group
        
        # Belief-space properties (three-valued logic: True, False, None=Unknown)
        self.is_alert = is_alert  # None = unknown, True = alert (wider FOV), False = relaxed
        self.observed = False  # Has thief gathered info about this guard?
        
        # Public announcement / knowledge sharing
        self.knows_intruder_present = False  # Has this guard been informed of intruder?
        self.communication_range = 100  # Range for instant communication
        
        # Actual properties (hidden from player initially)
        if is_alert is None:
            self._actual_alert = random.choice([True, False])
        else:
            self._actual_alert = is_alert
            
        self.patrol_speed = 0.5
        self.patrol_time = 0
        
    def get_effective_fov(self):
        """Returns actual FOV based on alert status"""
        if self._actual_alert:
            return 45  
        return 30 
    
    def get_effective_distance(self):
        """Returns actual vision distance based on alert status"""
        if self._actual_alert:
            return 400
        return 300
        
    def draw(self, screen):
        self.draw_fov(screen)
        
        color = RED
        if self.observed and self.is_alert is not None:
            pygame.draw.circle(screen, ORANGE, (int(self.x), int(self.y)), self.radius + 3)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)


        end_x = self.x + math.cos(math.radians(self.angle)) * self.radius
        end_y = self.y + math.sin(math.radians(self.angle)) * self.radius
        pygame.draw.line(screen, BLACK, (self.x, self.y), (end_x, end_y), 3)
        
        if self.knows_intruder_present:
            alert_radius = 15
            alert_y_offset = -35
            pygame.draw.circle(screen, RED, 
                             (int(self.x), int(self.y) + alert_y_offset), 
                             alert_radius)
            pygame.draw.circle(screen, (150, 0, 0), 
                             (int(self.x), int(self.y) + alert_y_offset), 
                             alert_radius, 2)
            
            # Draw exclamation mark
            font = pygame.font.Font(None, 24)
            text = font.render("!", True, WHITE)
            screen.blit(text, (int(self.x) - 4, int(self.y) + alert_y_offset - 10))
        
        # Draw uncertainty indicator
        elif not self.observed or self.is_alert is None:
            font = pygame.font.Font(None, 20)
            text = font.render("?", True, YELLOW)
            screen.blit(text, (int(self.x) - 5, int(self.y) - 25))
    
    def draw_fov(self, screen):
        fov_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        
        if self.observed and self.is_alert is not None:
            fov_angle = 45 if self.is_alert else 30
            fov_distance = 400 if self.is_alert else 300
        else:
            # Show uncertain FOV average
            fov_angle = 37.5
            fov_distance = 350
            
        points = [(self.x, self.y)]
        start_angle = self.angle - fov_angle / 2
        end_angle = self.angle + fov_angle / 2
        
        for angle in range(int(start_angle), int(end_angle) + 1, 2):
            rad = math.radians(angle)
            x = self.x + math.cos(rad) * fov_distance
            y = self.y + math.sin(rad) * fov_distance
            points.append((x, y))
        
        if len(points) > 2:
            # Use different colours for uncertain FOV
            color = YELLOW if (not self.observed or self.is_alert is None) else LIGHT_BLUE
            pygame.draw.polygon(fov_surface, color, points)
        
        screen.blit(fov_surface, (0, 0))
    
    def can_see(self, target):
        """Check if guard can actually see target (uses true properties)"""
        dx = target.x - self.x
        dy = target.y - self.y
        distance = math.sqrt(dx**2 + dy**2)
        
        actual_distance = self.get_effective_distance()
        if distance > actual_distance:
            return False
        
        angle_to_target = math.degrees(math.atan2(dy, dx))
        angle_diff = (angle_to_target - self.angle + 180) % 360 - 180
        
        actual_fov = self.get_effective_fov()
        return abs(angle_diff) <= actual_fov / 2
    
    def announce_intruder(self):
        """Public announcement: broadcast to all guards in the group"""
        for guard in self.guards_group:
            if guard is not self:
                # Calculate distance to other guard
                dx = guard.x - self.x
                dy = guard.y - self.y
                distance = math.sqrt(dx**2 + dy**2)
                
                # Communicate if within range (instant communication)
                if distance <= self.communication_range:
                    guard.knows_intruder_present = True
    
    def update(self):
        # Simple patrol behavior
        self.patrol_time += 0.02
        self.angle = (self.angle + math.sin(self.patrol_time) * 0.5) % 360

class Thief:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = RADIUS
        self.speed = 3
        self.observation_range = 80  # Range to gather information
        self.observing = False
        
    def move(self, keys):
        if keys[pygame.K_w]:
            self.y = max(self.radius, self.y - self.speed)
        if keys[pygame.K_s]:
            self.y = min(HEIGHT - self.radius, self.y + self.speed)
        if keys[pygame.K_a]:
            self.x = max(self.radius, self.x - self.speed)
        if keys[pygame.K_d]:
            self.x = min(WIDTH - self.radius, self.x + self.speed)
    def draw(self, screen):
        pygame.draw.circle(screen, GREEN, (int(self.x), int(self.y)), self.radius)
        
        # Draw observation range when observing
        if self.observing:
            pygame.draw.circle(screen, GRAY, (int(self.x), int(self.y)), 
                             self.observation_range, 2)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Belief-Space Guard Evasion - Uncertainty & Learning")
        self.clock = pygame.time.Clock()
        self.guards = []
        
        #guards with unknown alert status (None = unknown)
        guard1 = Guard(50, 100, 45, self.guards, is_alert=None)
        guard2 = Guard(550, 300, 225, self.guards, is_alert=None)
        
        self.guards.append(guard1)
        self.guards.append(guard2)
        self.thief = Thief(400, 350)
        self.running = True
        self.detected = False
        self.observation_mode = False
        self.information_gathered = 0
        self.steps_taken = 0
        self.goal_reached = False
        self.announcement_made = False  # track if public announcement occurred
        
        #goal position (top-left corner)
        self.goal_x = 300
        self.goal_y = 50
        self.goal_radius = 30
        self.show_instructions = True
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    #toggle observation mode(information gathering action)
                    self.observation_mode = not self.observation_mode
                    self.thief.observing = self.observation_mode
                elif event.key == pygame.K_r:
                    # Reset game
                    self.__init__()
                elif event.key == pygame.K_h:
                    self.show_instructions = not self.show_instructions
    
    def update(self):
        keys = pygame.key.get_pressed()
        
        #only move if not in observation mode
        if not self.observation_mode:
            self.thief.move(keys)
            self.steps_taken += 1
        
        #update guards
        for guard in self.guards:
            guard.update()
        
        #information gathering: observe nearby guards
        self.update_belief_state()
        #check if thief is detected (using actual guard properties)
        self.detected = False
        for guard in self.guards:
            if guard.can_see(self.thief):
                self.detected = True
                
                # Public announcement: guard announces to other guards
                if not guard.knows_intruder_present:
                    guard.knows_intruder_present = True
                    guard.announce_intruder()
                    self.announcement_made = True
                
                break
        
        #check if goal is reached
        dx = self.goal_x - self.thief.x
        dy = self.goal_y - self.thief.y
        if math.sqrt(dx**2 + dy**2) < self.goal_radius:
            self.goal_reached = True

    def update_belief_state(self):
        if self.observation_mode:
            for guard in self.guards:
                distance = self.compute_distance(self.thief, guard)
                
                if distance <= self.thief.observation_range and not guard.observed:
                    #transition from Unknown to Known
                    guard.observed = True
                    guard.is_alert = guard._actual_alert  # Reveal true property
                    self.information_gathered += 1

    def compute_distance(self, obj1, obj2):
        dx = obj1.x - obj2.x
        dy = obj1.y - obj2.y
        return math.sqrt(dx**2 + dy**2)
    def draw(self):
        self.screen.fill(WHITE)
        
        # Draw goal
        pygame.draw.circle(self.screen, (0, 200, 0), 
                          (self.goal_x, self.goal_y), 
                          self.goal_radius, 3)
        font = pygame.font.Font(None, 24)
        goal_text = font.render("GOAL", True, (0, 150, 0))
        self.screen.blit(goal_text, (self.goal_x - 25, self.goal_y - 10))
        
        #draw guards and their fov
        for guard in self.guards:
            guard.draw(self.screen)
        self.thief.draw(self.screen)
        font_large = pygame.font.Font(None, 36)
        font_small = pygame.font.Font(None, 24)
        
        if self.detected:
            text = font_large.render("DETECTED!", True, RED)
            self.screen.blit(text, (WIDTH // 2 - 70, 20))
        elif self.goal_reached and not self.detected:
            text = font_large.render("SUCCESS!", True, GREEN)
            self.screen.blit(text, (WIDTH // 2 - 70, 20))
        
        instructions = [
            "WASD: Move thief",
            "SPACE: Observe mode (hold near guards)",
            "R: Reset",
            f"Info gathered: {self.information_gathered}/2",
            # f"Steps: {self.steps_taken}",
        ]
        
        if self.observation_mode:
            instructions.append("OBSERVING...")
        if self.show_instructions:
            y_offset = HEIGHT - 140
            for instruction in instructions:
                text = font_small.render(instruction, True, BLACK)
                self.screen.blit(text, (10, y_offset))
                y_offset += 25
        
        #legend
        legend_y = 60
        legend_items = [
            ("? = Unknown guard property", YELLOW),
            ("Orange border = Observed guard", ORANGE),
            ("Red circle = Knows intruder", RED),
            ("Yellow FOV = Uncertain", YELLOW),
            ("Blue FOV = Known", LIGHT_BLUE),
        ]
        
        if self.show_instructions:
            for text_str, color in legend_items:
                text = font_small.render(text_str, True, color if color != WHITE else BLACK)
                self.screen.blit(text, (10, legend_y))
                legend_y += 22
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

# Run the game
if __name__ == "__main__":
    game = Game()
    game.run()