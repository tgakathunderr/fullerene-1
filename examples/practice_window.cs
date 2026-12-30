// A small harmless Windows program to practise on. It keeps nothing and closes itself.
//   practice_window.exe TITLE LOGFILE SECONDS
using System;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

class Practice : Form {
    readonly TextBox user, city;
    readonly CheckBox news, dark;
    readonly RadioButton small, large;
    readonly Label said;
    readonly string log;

    T Put<T>(T c, int x, int y, int w, string text = "") where T : Control {
        c.SetBounds(x, y, w, 23); c.Text = text; Controls.Add(c); return c;
    }

    Practice(string title, string log, int seconds) {
        this.log = log; Text = title; ClientSize = new Size(340, 290);
        StartPosition = FormStartPosition.Manual; Location = new Point(40, 40);
        Put(new Label(), 15, 18, 90, "Username");
        user = Put(new TextBox { Name = "username", AccessibleName = "Username" }, 120, 15, 180);
        Put(new Label(), 15, 53, 90, "City");
        city = Put(new TextBox { Name = "city", AccessibleName = "City" }, 120, 50, 180);
        news = Put(new CheckBox(), 120, 85, 160, "Newsletter");
        dark = Put(new CheckBox(), 120, 112, 160, "Dark mode");
        small = Put(new RadioButton(), 120, 142, 80, "Small");
        large = Put(new RadioButton(), 210, 142, 80, "Large");
        foreach (var name in new[] { "Submit", "Cancel" })
            Button(name, name == "Submit" ? 120 : 210, 180, 80);
        Button("Delete account", 120, 215, 170);
        said = Put(new Label { Name = "result" }, 15, 250, 320);
        var clock = new Timer { Interval = seconds * 1000 };
        clock.Tick += (s, e) => Close();
        clock.Start();
    }

    protected override bool ShowWithoutActivation { get { return true; } }

    void Button(string name, int x, int y, int w) {
        Put(new Button(), x, y, w, name).Click += (s, e) => {
            said.Text = string.Format("{0} user={1} city={2} news={3} dark={4} small={5} large={6}",
                name, user.Text, city.Text, news.Checked, dark.Checked, small.Checked, large.Checked);
            if (log != "") File.AppendAllText(log, said.Text + "\n");
        };
    }

    [STAThread]
    static void Main(string[] a) {
        Application.EnableVisualStyles();
        Application.Run(new Practice(a.Length > 0 ? a[0] : "Fullerene practice",
            a.Length > 1 ? a[1] : "", a.Length > 2 ? int.Parse(a[2]) : 60));
    }
}
