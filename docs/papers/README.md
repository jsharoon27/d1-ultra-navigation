# Papers stored in this repository

Only papers whose authors published them under a Creative Commons licence are copied here;
those licences allow redistribution with credit. Each file is the unmodified PDF from the
source in the last column. Copyright stays with the authors.

| File | Paper | Licence | Source |
| --- | --- | --- | --- |
| [NoMaD Goal Masked Diffusion Policies](NoMaD_Goal_Masked_Diffusion_Policies_arXiv-2310.07896.pdf) | Ajay Sridhar, Dhruv Shah, Catherine Glossop, Sergey Levine. "NoMaD: Goal Masked Diffusion Policies for Navigation and Exploration." | CC BY 4.0 | <https://arxiv.org/abs/2310.07896> |
| [ROS2 Mobile Robotics Algorithms Survey](ROS2_Mobile_Robotics_Algorithms_Survey_arXiv-2307.15236.pdf) | Steve Macenski, Tom Moore, David Lu, Alexey Merzlyakov, Michael Ferguson. "From the Desks of ROS Maintainers: A Survey of Modern & Capable Mobile Robotics Algorithms in the Robot Operating System 2." | CC BY 4.0 | <https://arxiv.org/abs/2307.15236> |
| [Smac Planner Cost-Aware Feasible Planning](Smac_Planner_Cost-Aware_Feasible_Planning_arXiv-2401.13078.pdf) | Steve Macenski, Matthew Booker, Joshua Wallace, Tobias Fischer. "Open-Source, Cost-Aware Kinematically Feasible Planning for Mobile and Surface Robotics." | CC BY 4.0 | <https://arxiv.org/abs/2401.13078> |
| [Regulated Pure Pursuit](Regulated_Pure_Pursuit_arXiv-2305.20026.pdf) | Steve Macenski, Shrijit Singh, Francisco Martin, Jonatan Gines. "Regulated Pure Pursuit for Robot Path Tracking." | CC BY 4.0 | <https://arxiv.org/abs/2305.20026> |
| [ROS2 Design Architecture Uses](ROS2_Design_Architecture_Uses_arXiv-2211.07752.pdf) | Steve Macenski, Tully Foote, Brian Gerkey, Chris Lalancette, William Woodall. "Robot Operating System 2: Design, Architecture, and Uses In The Wild." | CC BY-SA 4.0 | <https://arxiv.org/abs/2211.07752> |
| [Quaternion Kinematics Error-State Kalman Filter](Quaternion_Kinematics_Error-State_Kalman_Filter_arXiv-1711.02508.pdf) | Joan Solà. "Quaternion kinematics for the error-state Kalman filter." | CC BY-NC-SA 4.0 | <https://arxiv.org/abs/1711.02508> |
| [Micro Lie Theory State Estimation](Micro_Lie_Theory_State_Estimation_arXiv-1812.01537.pdf) | Joan Solà, Jeremie Deray, Dinesh Atchuthan. "A micro Lie theory for state estimation in robotics." | CC BY-NC-SA 4.0 | <https://arxiv.org/abs/1812.01537> |
| [Walk These Ways Legged Locomotion](Walk_These_Ways_Legged_Locomotion_arXiv-2212.03238.pdf) | Gabriel B Margolis, Pulkit Agrawal. "Walk These Ways: Tuning Robot Control for Generalization with Multiplicity of Behavior." | CC BY 4.0 | <https://arxiv.org/abs/2212.03238> |
| [SLAM Toolbox JOSS](SLAM_Toolbox_JOSS-10.21105.joss.02783.pdf) | Steve Macenski, Ivona Jambrecic. "SLAM Toolbox: SLAM for the dynamic world." Journal of Open Source Software 6(61), 2783, 2021. | CC BY 4.0 | <https://doi.org/10.21105/joss.02783> |

Licence texts: <https://creativecommons.org/licenses/by/4.0/>,
<https://creativecommons.org/licenses/by-sa/4.0/>,
<https://creativecommons.org/licenses/by-nc-sa/4.0/>. The two CC BY-NC-SA papers may not
be used commercially.

## Why the other papers are not here

I checked the licence of every arXiv paper in [../PUBLICATIONS.md](../PUBLICATIONS.md).
The rest use arXiv's standard licence, which lets arXiv distribute the paper but gives
nobody else the right to re-publish it; IEEE, ACM and other publisher versions are the
same. They are free to read at the links in that list. Download them for your own use with:

```bash
python3 scripts/fetch_papers.py            # saves into docs/papers/local/ (ignored by git)
```
