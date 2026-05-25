import turtle
import time
import random

# 游戏初始延迟（速度）
delay = 0.1
score = 0
high_score = 0

# 创建窗口
wn = turtle.Screen()
wn.title("经典贪吃蛇")
wn.bgcolor("black")
wn.setup(width=600, height=600)
wn.tracer(0)  # 关闭自动刷新，手动控制动画

# 蛇头
head = turtle.Turtle()
head.speed(0)
head.shape("square")
head.color("white")
head.penup()
head.goto(0, 0)
head.direction = "stop"

# 食物
food = turtle.Turtle()
food.speed(0)
food.shape("circle")
food.color("red")
food.penup()
food.goto(0, 100)

# 蛇身列表
segments = []

# 分数显示
pen = turtle.Turtle()
pen.speed(0)
pen.shape("square")
pen.color("white")
pen.penup()
pen.hideturtle()
pen.goto(0, 260)
pen.write("分数: 0  最高分: 0", align="center", font=("Courier", 24, "normal"))


# 方向控制函数
def go_up():
    if head.direction != "down":
        head.direction = "up"

def go_down():
    if head.direction != "up":
        head.direction = "down"

def go_left():
    if head.direction != "right":
        head.direction = "left"

def go_right():
    if head.direction != "left":
        head.direction = "right"


# 蛇移动函数
def move():
    if head.direction == "up":
        y = head.ycor()
        head.sety(y + 20)

    if head.direction == "down":
        y = head.ycor()
        head.sety(y - 20)

    if head.direction == "left":
        x = head.xcor()
        head.setx(x - 20)

    if head.direction == "right":
        x = head.xcor()
        head.setx(x + 20)


# 键盘绑定
wn.listen()
wn.onkeypress(go_up, "Up")
wn.onkeypress(go_down, "Down")
wn.onkeypress(go_left, "Left")
wn.onkeypress(go_right, "Right")

# 重置游戏状态
def reset_game():
    global delay, score
    time.sleep(1)
    head.goto(0, 0)
    head.direction = "stop"
    for seg in segments:
        seg.goto(1000, 1000)
    segments.clear()
    score = 0
    delay = 0.1
    pen.clear()
    pen.write("分数: {}  最高分: {}".format(score, high_score), align="center", font=("Courier", 24, "normal"))


# 主游戏循环
running = True

def game_loop():
    global running, delay, score, high_score
    if not running:
        return

    try:
        wn.update()
    except turtle.Terminator:
        running = False
        return

    # 检查是否碰到墙壁
    if head.xcor() > 290 or head.xcor() < -290 or head.ycor() > 290 or head.ycor() < -290:
        reset_game()

    # 检查是否吃到食物
    if head.distance(food) < 20:
        # 随机移动食物位置
        x = random.randint(-290, 290)
        y = random.randint(-290, 290)
        food.goto(x, y)

        # 添加一个新身体段
        new_segment = turtle.Turtle()
        new_segment.speed(0)
        new_segment.shape("square")
        new_segment.color("grey")
        new_segment.penup()
        segments.append(new_segment)

        # 缩短延迟（加快速度）
        delay -= 0.001

        # 增加分数
        score += 10
        if score > high_score:
            high_score = score
        pen.clear()
        pen.write("分数: {}  最高分: {}".format(score, high_score), align="center", font=("Courier", 24, "normal"))

    # 将身体段从后往前移动（每个段移动到前一个段的位置）
    for index in range(len(segments) - 1, 0, -1):
        x = segments[index - 1].xcor()
        y = segments[index - 1].ycor()
        segments[index].goto(x, y)

    # 将第一个身体段移动到蛇头的位置
    if len(segments) > 0:
        x = head.xcor()
        y = head.ycor()
        segments[0].goto(x, y)

    move()

    # 检查是否碰到自己的身体
    for seg in segments:
        if seg.distance(head) < 20:
            reset_game()
            break

    wn.ontimer(game_loop, int(delay * 1000))


# 启动游戏循环
wn.ontimer(game_loop, int(delay * 1000))
wn.mainloop()